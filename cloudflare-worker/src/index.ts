// src/index.ts - yt-dlp (Render) backend version

export interface Env {}

const BACKEND = "https://YOUR-APP.onrender.com"; // <-- Render URL eka methana danna (/ ekak naha ekata)

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

export default {
  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") return new Response(null, { headers: CORS });
    if (url.pathname === "/") return new Response(HOME, { headers: { "Content-Type": "text/html", ...CORS } });

    if (url.pathname === "/api") {
      const videoUrl = url.searchParams.get("url");
      const quality = url.searchParams.get("quality") || "1080";
      const type = url.searchParams.get("type") || "video"; // video | audio

      if (!videoUrl) return json({ success: false, error: "Link eka dapan bn" }, 400);

      try {
        const r = await fetch(`${BACKEND}/info?url=${encodeURIComponent(videoUrl)}`);
        const j: any = await r.json();
        if (!r.ok || !j.success) {
          return json({ success: false, error: j.error || "Backend error" }, 502);
        }

        const all_links = type === "audio" ? j.audio : j.video;
        const main = all_links.find((v: any) => v.quality === quality + "p") || all_links[all_links.length - 1];

        return json({
          success: true,
          source: "yt-dlp",
          title: j.title,
          author: j.author,
          thumbnail: j.thumbnail,
          videoId: j.videoId,
          download_url: main?.download_url,
          all_links,
        }, 200);
      } catch (e) {
        return json({ success: false, error: "Server eka ekka connect wenna bari una: " + (e as Error).message }, 503);
      }
    }
    return new Response("Not Found", { status: 404, headers: CORS });
  }
};

function json(o: any, s: number) {
  return new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", ...CORS } });
}

const HOME = `<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>YT Downloader 2026</title><style>body{font-family:sans-serif;background:#0f0f0f;color:#fff;text-align:center;padding:18px}input{width:92%;max-width:550px;padding:13px;border-radius:10px;border:none}select{padding:13px;border-radius:10px;margin:5px}button{padding:13px 22px;border-radius:10px;background:#ff0000;color:#fff;border:none;font-weight:bold;margin-top:10px;cursor:pointer}.card{background:#1f1f1f;padding:15px;border-radius:12px;max-width:600px;margin:15px auto;text-align:left}a{display:block;background:#2a2a2a;padding:12px;border-radius:8px;color:#4da6ff;text-decoration:none;margin:8px 0;font-weight:bold}img{width:100%;border-radius:10px}.badge{background:green;padding:3px 8px;border-radius:5px;font-size:12px}</style></head><body><h2>🎬 YT Downloader 2026 - No Error</h2><input id="u" placeholder="YouTube link eka dapan..."><br><select id="q"><option value="360">360p</option><option value="720">720p</option><option value="1080" selected>1080p</option></select><select id="t"><option value="video">Video</option><option value="audio">Audio MP3</option></select><br><button onclick="get()">GET LINKS</button><div id="out"></div><script>async function get(){const u=document.getElementById('u').value;const q=document.getElementById('q').value;const t=document.getElementById('t').value;const o=document.getElementById('out');if(!u){o.innerHTML='Link eka dapan bn';return;}o.innerHTML='Loading... yt-dlp eken gannawa ⏳';try{const r=await fetch('/api?url='+encodeURIComponent(u)+'&quality='+q+'&type='+t);const j=await r.json();if(!j.success){o.innerHTML='❌ '+j.error+'<br><img src="'+(j.thumbnail||'')+'" style="width:200px">';return;}let h='<div class="card"><img src="'+j.thumbnail+'"><h3>'+j.title+'</h3><p>'+j.author+' <span class="badge">'+j.source+'</span></p></div>';h+='<div class="card"><h3>⬇️ DOWNLOAD LINKS</h3>'+(j.all_links||[]).map(d=>'<a href="'+d.download_url+'" target="_blank">📥 '+d.label+' - DOWNLOAD</a>').join('')+'</div>';o.innerHTML=h;}catch(e){o.innerHTML='Error: '+e.message;}}</script></body></html>`;
