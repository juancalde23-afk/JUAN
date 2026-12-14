// Pide contraseña antes de mostrar el tablero. La clave vive en la variable DASH_PASSWORD de Netlify.
import type { Config, Context } from "@netlify/edge-functions";

const COOKIE = "tablero_ok";

async function token(pw: string): Promise<string> {
  const data = new TextEncoder().encode("tablero-trafico:" + pw);
  const hash = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(hash)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function login(error = false): Response {
  const html = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Tablero de tráfico</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0a2540;color:#fff;font:17px/1.5 system-ui,sans-serif}
form{width:min(340px,90vw)}h1{font-weight:300;font-size:30px;margin:0 0 6px}p{color:#9fb6cc;margin:0 0 18px}
input,button{width:100%;box-sizing:border-box;font:inherit;padding:14px;border-radius:10px;border:1px solid #24486e;margin-bottom:12px}
input{background:#0f2f52;color:#fff}button{background:#8fd3ff;color:#0a2540;font-weight:700;border:0;cursor:pointer}
.e{color:#ff5c8a}</style></head><body><form method="post" action="/entrar">
<h1>Tablero de tráfico</h1><p>Opérate y Laser House</p>
${error ? '<p class="e">Contraseña incorrecta. Intenta de nuevo.</p>' : ""}
<label for="p" style="position:absolute;left:-9999px">Contraseña</label>
<input id="p" name="clave" type="password" placeholder="Contraseña" autocomplete="current-password" autofocus required>
<button type="submit">Entrar</button></form></body></html>`;
  return new Response(html, {
    status: error ? 401 : 200,
    headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex" },
  });
}

export default async (req: Request, context: Context) => {
  const pw = Netlify.env.get("DASH_PASSWORD");
  if (!pw) return new Response("Tablero sin configurar", { status: 503 });
  const ok = await token(pw);
  const url = new URL(req.url);

  if (url.pathname === "/entrar" && req.method === "POST") {
    const form = await req.formData();
    const clave = String(form.get("clave") ?? "").trim();
    if (clave !== pw) return login(true);
    context.cookies.set({ name: COOKIE, value: ok, path: "/", httpOnly: true, secure: true, sameSite: "Lax", maxAge: 60 * 60 * 24 * 120 });
    return new Response(null, { status: 303, headers: { location: "/" } });
  }

  if (context.cookies.get(COOKIE) === ok) return; // sigue al archivo pedido
  return login(false);
};

export const config: Config = { path: "/*", excludedPath: ["/favicon.ico"] };
