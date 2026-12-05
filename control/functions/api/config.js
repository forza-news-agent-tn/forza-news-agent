// Cloudflare Pages Function: password-protected read/write of agent-config.json in the GitHub repo.
// Secrets (set in Cloudflare Pages settings, never in code): CONTROL_PASSWORD, GH_TOKEN.
// The token is limited to one repo (contents + actions). This API cannot touch repo secrets or DRY_RUN.
const REPO = "forza-news-agent-tn/forza-news-agent";
const FILE = "agent-config.json";
const BRANCH = "main";

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });

async function sha256(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return new Uint8Array(b);
}
async function passwordOk(given, expected) {
  if (!expected || !given) return false;
  const a = await sha256(given), b = await sha256(expected);
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i];
  return d === 0;
}

const clean = (s, n) =>
  String(s ?? "").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f<>]/g, " ").trim().slice(0, n);
const list = (v, maxItems, maxLen) =>
  (Array.isArray(v) ? v : String(v ?? "").split("\n"))
    .map((x) => clean(x, maxLen).replace(/\|/g, " ").trim())
    .filter(Boolean)
    .slice(0, maxItems);

function validate(b) {
  const mp = parseInt(b.max_posts, 10);
  return {
    paused: b.paused === true,
    queries: list(b.queries, 8, 80),
    extra_sources: list(b.extra_sources, 20, 60),
    max_posts: Number.isFinite(mp) ? Math.min(5, Math.max(1, mp)) : 2,
    style: clean(b.style, 300),
    order: clean(b.order, 600),
  };
}

const gh = (env, path, init = {}) =>
  fetch("https://api.github.com" + path, {
    ...init,
    headers: {
      authorization: "Bearer " + env.GH_TOKEN,
      accept: "application/vnd.github+json",
      "user-agent": "forza-control-page",
      "x-github-api-version": "2022-11-28",
      ...(init.headers || {}),
    },
  });

const b64 = (s) => btoa(String.fromCharCode(...new TextEncoder().encode(s)));
const unb64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g, "")), (c) => c.charCodeAt(0)));

export async function onRequest({ request, env }) {
  const ok = await passwordOk(request.headers.get("x-password"), env.CONTROL_PASSWORD);
  if (!ok) {
    await new Promise((r) => setTimeout(r, 1200));
    return json({ error: "كلمة السر غالطة" }, 401);
  }
  if (!env.GH_TOKEN) return json({ error: "GH_TOKEN غير مضبوط" }, 500);
  const url = new URL(request.url);

  if (request.method === "GET") {
    const r = await gh(env, `/repos/${REPO}/contents/${FILE}?ref=${BRANCH}`);
    if (!r.ok) return json({ error: "ما نجمتش نقرا الإعدادات (" + r.status + ")" }, 502);
    const f = await r.json();
    let cfg = {};
    try { cfg = JSON.parse(unb64(f.content)); } catch (e) {}
    return json({ config: validate(cfg) });
  }

  if (request.method === "POST" && url.searchParams.get("run") === "1") {
    const r = await gh(env, `/repos/${REPO}/actions/workflows/news.yml/dispatches`, {
      method: "POST",
      body: JSON.stringify({ ref: BRANCH }),
    });
    return r.status === 204 ? json({ ok: true }) : json({ error: "فشل التشغيل (" + r.status + ")" }, 502);
  }

  if (request.method === "PUT") {
    let body;
    try { body = await request.json(); } catch (e) { return json({ error: "طلب غير صالح" }, 400); }
    const cfg = validate(body);
    const cur = await gh(env, `/repos/${REPO}/contents/${FILE}?ref=${BRANCH}`);
    const sha = cur.ok ? (await cur.json()).sha : undefined;
    const r = await gh(env, `/repos/${REPO}/contents/${FILE}`, {
      method: "PUT",
      body: JSON.stringify({
        message: "config update from control page",
        content: b64(JSON.stringify(cfg, null, 2) + "\n"),
        branch: BRANCH,
        sha,
      }),
    });
    return r.ok ? json({ ok: true, config: cfg }) : json({ error: "فشل الحفظ (" + r.status + ")" }, 502);
  }

  return json({ error: "method" }, 405);
}
