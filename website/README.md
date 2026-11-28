# Shiori website

The project site at https://shiori.yasharth.xyz. A static Vite page, separate from the app: nothing in `app/`, `core/` or `sidecar/` uses it.

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # static site in dist/
```

## Deploy

Vercel project with Root Directory `website` (Vite is detected). Domain `shiori.yasharth.xyz`: a Cloudflare CNAME `shiori` to `cname.vercel-dns.com`, proxy off (DNS only).

Download links come from the latest GitHub release at page load, with the v0.1.2 links in the HTML as a fallback.

## Trailer

`trailer/` holds the launch trailer: a GSAP timeline built from real app screenshots (`public/shots/`), cut to the music.

The music is "Forward to the Future" from the [ElevenLabs free advertising library](https://elevenlabs.io/music/advertising) (royalty free, no copyright claimed). `trailer/music.m4a` is that MP3 cut so the drums land on the app reveal:

```bash
ffmpeg -ss 9.653 -t 36.552 -i forward-to-the-future.mp3 -af "volume=-2dB,afade=t=in:d=0.35,afade=t=out:st=34.05:d=2.5" -c:a aac -b:a 192k trailer/music.m4a
```

The scene changes in `trailer.js` sit on the track's bar grid (`BEAT`, `DROP`, `B(k)`). Using another track means measuring its tempo and drop and changing those two numbers.

```bash
npx vite --port 5179                                # from website/, leave running
../app/node_modules/.bin/electron trailer/render.cjs   # from website/: writes public/trailer.mp4
```

Open http://localhost:5179/trailer/ to watch it live, or `/trailer/?t=21.5` to see one frame. Don't edit files while it renders: a hot reload restarts the page and stops the render.

Screens and tender pages come from open-license documents only (Wakayama Prefecture, Digital Agency).
