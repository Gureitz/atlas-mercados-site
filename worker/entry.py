"""Worker do site (Cloudflare, Python): porteiro da área logada.

Só roda nos caminhos de `run_worker_first` (wrangler.jsonc): /entrar, /sair,
/conta, /admin e /_cofre. O resto do site é servido direto dos arquivos
estáticos, sem passar por aqui.

- GET /entrar          formulário (arquivo estático entrar.html)
- POST /entrar         confere a senha contra o manifesto público
                       (_cofre/usuarios.json); certo → cookie de sessão e 303
                       para a página pedida antes (ou /conta); errado → 401
                       com a página entrar/falhou
- GET /sair            apaga o cookie
- /conta, /admin/...   decifra _cofre/<caminho>.bin com a chave da área que a
                       sessão abre (web/cofre.py) e serve o HTML, sem cache
- /_cofre/...          404 (os blobs só saem decifrados, por aqui)

Não guarda segredo nenhum: o manifesto só tem sal, papel e as chaves das áreas
cifradas com a chave de cada senha. Copiado para o repositório do site por
scripts/publicar.py, junto com cofre.py.
"""

from urllib.parse import parse_qs, urlparse

from workers import Response, WorkerEntrypoint

import cofre

PRIVADO = {"cache-control": "private, no-store", "x-robots-tag": "noindex, nofollow",
           "referrer-policy": "same-origin", "x-frame-options": "DENY",
           "x-content-type-options": "nosniff"}
DURACAO = 7 * 24 * 3600
VOLTA = "atlas_volta"


def _cookie(nome, valor, idade):
    return f"{nome}={valor}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age={idade}"


def _redireciona(destino, cookies=()):
    from js import Headers                       # um Set-Cookie por cookie: dict não repete chave
    h = Headers.new()
    h.set("location", destino)
    for k, v in PRIVADO.items():
        h.set(k, v)
    for c in cookies:
        h.append("set-cookie", c)
    return Response("", status=303, headers=h)


async def _corpo_bytes(r):
    """Corpo binário da resposta dos assets: o Response do SDK `workers` (bytes()),
    ou o objeto JS por baixo (arrayBuffer())."""
    f = getattr(r, "bytes", None)
    if f is not None:
        b = await f()
        return bytes(b) if isinstance(b, (bytes, bytearray, memoryview)) else b.to_bytes()
    js = getattr(r, "js_object", r)
    return (await js.arrayBuffer()).to_bytes()


def _volta(cabecalho, paginas):
    for parte in (cabecalho or "").split(";"):
        nome, _, valor = parte.strip().partition("=")
        if nome == VOLTA and valor in paginas:
            return valor
    return None


class Default(WorkerEntrypoint):
    async def _asset(self, origem, caminho):
        return await self.env.ASSETS.fetch(origem + caminho)

    async def _manifesto(self, origem):
        import json
        r = await self._asset(origem, "/_cofre/usuarios.json")
        if r.status != 200:
            return None
        return json.loads(await r.text())

    async def _pagina_estatica(self, origem, caminho, status):
        r = await self._asset(origem, caminho)
        return Response(await r.text(), status=status,
                        headers={"content-type": "text/html; charset=utf-8", **PRIVADO})

    async def fetch(self, request):
        u = urlparse(request.url)
        origem = f"{u.scheme}://{u.netloc}"
        caminho = u.path.rstrip("/") or "/"
        cookie = request.headers.get("cookie")

        if caminho.startswith("/_cofre"):
            return Response("Not found", status=404, headers=PRIVADO)

        if caminho == "/sair":
            return _redireciona("/", [_cookie(cofre.COOKIE, "", 0), _cookie(VOLTA, "", 0)])

        m = await self._manifesto(origem)
        if m is None:
            return await self._pagina_estatica(origem, "/404", 404)
        paginas = m.get("paginas", {})

        if caminho == "/entrar":
            if request.method != "POST":
                return await self._pagina_estatica(origem, "/entrar", 200)
            campos = parse_qs(await request.text())
            usuario = (campos.get("usuario") or [""])[0].strip()
            senha = (campos.get("senha") or [""])[0].strip()
            ku = cofre.entrar(m, usuario, senha)
            if ku is None:
                return await self._pagina_estatica(origem, "/entrar/falhou", 401)
            destino = _volta(cookie, paginas) or "/conta"
            return _redireciona(destino, [_cookie(cofre.COOKIE, cofre.valor_cookie(usuario, ku), DURACAO),
                                          _cookie(VOLTA, "", 0)])

        area = cofre.area_de(caminho, paginas)
        if area is None:
            return await self._pagina_estatica(origem, "/404", 404)
        lido = cofre.ler_cookie(cookie)
        if not lido or not cofre.sessao_valida(m, *lido):
            return _redireciona("/entrar", [_cookie(VOLTA, caminho, 600)])
        chave = cofre.chave_da_area(m, lido[0], lido[1], area)
        if chave is None:                                   # logado, mas o papel não abre esta área
            return await self._pagina_estatica(origem, "/entrar/sem-acesso", 403)
        r = await self._asset(origem, cofre.caminho_blob(caminho))
        if r.status != 200:
            return await self._pagina_estatica(origem, "/404", 404)
        blob = await _corpo_bytes(r)
        html = cofre.decifrar(chave, blob)
        if html is None:                                    # publicação nova trocou a chave: entrar de novo
            return _redireciona("/entrar", [_cookie(cofre.COOKIE, "", 0), _cookie(VOLTA, caminho, 600)])
        return Response(html.decode("utf-8"), status=200,
                        headers={"content-type": "text/html; charset=utf-8", **PRIVADO})
