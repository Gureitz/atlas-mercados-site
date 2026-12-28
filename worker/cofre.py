"""Cofre da área logada: páginas cifradas com chave que só a senha abre.

O site é estático e o repositório dele é público, então página de acesso
restrito não pode ir em texto aberto para o public/. O freeze grava cada página
da área logada CIFRADA (public/_cofre/<caminho>.bin); o Worker da Cloudflare
(web/worker/entry.py) decifra na hora, para quem tem a sessão, e serve o HTML.

Esquema (só biblioteca padrão — este mesmo arquivo roda no Worker, em Pyodide,
e no Python local):

- Chave do usuário  KU = PBKDF2-HMAC-SHA256(senha, sal, ITERACOES).
- Chave de cada área (conta, admin)  CA = 32 bytes aleatórios, novos a cada
  publicação. O manifesto (_cofre/usuarios.json) guarda, por usuário, CA
  cifrada com KU para cada área que o papel dele abre ("envelope"): quem não
  tem a senha não abre a área, e um usuário sem papel de admin não recebe CA
  da área admin.
- Cifra autenticada: zlib → XOR com o fluxo SHAKE-256(ke ‖ nonce) → HMAC-SHA256
  (km, versão ‖ nonce ‖ cifrado), com ke e km derivadas de K por HMAC
  (cifra-depois-autentica). Nonce de 16 bytes aleatório por blob.
- Sessão: cookie HttpOnly/Secure "usuario:KU" (base64url). Vale até a senha
  mudar; sair apaga o cookie.

As senhas são geradas pelo scripts/criar_usuario.py (≥ 120 bits aleatórios),
por isso PBKDF2 com poucas iterações basta e cabe nos 10 ms de CPU do plano
gratuito do Workers. Senha escolhida por pessoa pediria derivação lenta — aí o
caminho é o Cloudflare Access.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import zlib

VERSAO = b"AM1"
ITERACOES = 300
COOKIE = "atlas_sessao"
AREAS = {"admin": ("conta", "admin"), "usuario": ("conta",)}   # papel → áreas que abre


def b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).decode("ascii").rstrip("=")


def de_b64(texto: str) -> bytes:
    texto = texto.strip()
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def _pbkdf2_sha256(senha: bytes, sal: bytes, iteracoes: int) -> bytes:
    """PBKDF2-HMAC-SHA256 de um bloco (32 bytes), só com hashlib.sha256.

    O Pyodide do Worker não tem hashlib.pbkdf2_hmac (falta o OpenSSL); o
    resultado é idêntico ao da função nativa (tests/test_acesso.py confere).
    """
    chave = hashlib.sha256(senha).digest() if len(senha) > 64 else senha
    chave = chave.ljust(64, b"\0")
    interno, externo = hashlib.sha256(bytes(x ^ 0x36 for x in chave)), hashlib.sha256(bytes(x ^ 0x5C for x in chave))

    def prf(msg: bytes) -> bytes:
        i = interno.copy()
        i.update(msg)
        o = externo.copy()
        o.update(i.digest())
        return o.digest()

    u = prf(sal + b"\x00\x00\x00\x01")
    t = int.from_bytes(u, "big")
    for _ in range(iteracoes - 1):
        u = prf(u)
        t ^= int.from_bytes(u, "big")
    return t.to_bytes(32, "big")


def derivar(senha: str, sal: bytes, iteracoes: int = ITERACOES) -> bytes:
    if hasattr(hashlib, "pbkdf2_hmac"):
        return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, iteracoes, 32)
    return _pbkdf2_sha256(senha.encode("utf-8"), sal, iteracoes)


def _subchaves(chave: bytes) -> tuple[bytes, bytes]:
    return (hmac.new(chave, b"atlas-cifra", hashlib.sha256).digest(),
            hmac.new(chave, b"atlas-autentica", hashlib.sha256).digest())


def _xor(a: bytes, b: bytes) -> bytes:
    if not a:
        return b""
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(len(a), "little")


def cifrar(chave: bytes, dados: bytes) -> bytes:
    ke, km = _subchaves(chave)
    nonce = os.urandom(16)
    corpo = zlib.compress(dados, 9)
    cifrado = _xor(corpo, hashlib.shake_256(ke + nonce).digest(len(corpo)))
    tag = hmac.new(km, VERSAO + nonce + cifrado, hashlib.sha256).digest()
    return VERSAO + nonce + tag + cifrado


def decifrar(chave: bytes, blob: bytes) -> bytes | None:
    """O conteúdo, ou None se a chave não é a certa ou o blob foi alterado."""
    if len(blob) < 51 or blob[:3] != VERSAO:
        return None
    ke, km = _subchaves(chave)
    nonce, tag, cifrado = blob[3:19], blob[19:51], blob[51:]
    if not hmac.compare_digest(tag, hmac.new(km, VERSAO + nonce + cifrado, hashlib.sha256).digest()):
        return None
    return zlib.decompress(_xor(cifrado, hashlib.shake_256(ke + nonce).digest(len(cifrado))))


# --------------------------------------------------------------------------- #
# Manifesto e sessão                                                           #
# --------------------------------------------------------------------------- #
def montar_manifesto(usuarios: dict, paginas: dict[str, str]) -> tuple[dict, dict[str, bytes]]:
    """usuarios = {nome: {"sal": hex, "iteracoes": n, "ku": hex, "papel": ...}} (arquivo local, fora do repo).

    Devolve (manifesto público, {área: chave da área}). O manifesto não tem
    nada que abra uma área sem a senha: só sal, iterações, papel e as chaves
    das áreas cifradas com KU.
    """
    chaves = {a: os.urandom(32) for a in ("conta", "admin")}
    pub = {}
    for nome, u in usuarios.items():
        ku = bytes.fromhex(u["ku"])
        pub[nome] = {"sal": u["sal"], "iteracoes": u["iteracoes"], "papel": u["papel"],
                     "areas": {a: b64(cifrar(ku, chaves[a])) for a in AREAS[u["papel"]]}}
    return {"versao": 1, "usuarios": pub, "paginas": paginas}, chaves


def caminho_blob(caminho: str) -> str:
    """/admin/manutencao → /_cofre/admin/manutencao.bin (o que o Worker busca nos assets)."""
    return "/_cofre" + (caminho.rstrip("/") or "/conta") + ".bin"


def area_de(caminho: str, paginas: dict[str, str]) -> str | None:
    return paginas.get(caminho.rstrip("/") or "/")


def valor_cookie(usuario: str, ku: bytes) -> str:
    return f"{usuario}:{b64(ku)}"


def ler_cookie(cabecalho: str | None) -> tuple[str, bytes] | None:
    for parte in (cabecalho or "").split(";"):
        nome, _, valor = parte.strip().partition("=")
        if nome == COOKIE and ":" in valor:
            usuario, _, chave = valor.partition(":")
            try:
                ku = de_b64(chave)
            except Exception:
                return None
            return (usuario, ku) if len(ku) == 32 else None
    return None


def chave_da_area(manifesto: dict, usuario: str, ku: bytes, area: str) -> bytes | None:
    """A chave da área, se a sessão abre essa área; None se não abre ou a sessão não vale."""
    u = manifesto.get("usuarios", {}).get(usuario)
    if not u or area not in u.get("areas", {}):
        return None
    return decifrar(ku, de_b64(u["areas"][area]))


def sessao_valida(manifesto: dict, usuario: str, ku: bytes) -> bool:
    return chave_da_area(manifesto, usuario, ku, "conta") is not None


def entrar(manifesto: dict, usuario: str, senha: str) -> bytes | None:
    """KU do usuário se a senha confere (abre a área "conta"); None se não."""
    u = manifesto.get("usuarios", {}).get(usuario)
    if not u or not senha:
        return None
    ku = derivar(senha, bytes.fromhex(u["sal"]), int(u["iteracoes"]))
    return ku if sessao_valida(manifesto, usuario, ku) else None


def manifesto_json(manifesto: dict) -> str:
    return json.dumps(manifesto, ensure_ascii=False, indent=1)
