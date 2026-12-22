# Islamic Motion Reel (Remotion) — kaise kaam karta hai

Ye naya pipeline purane `ig_bot.py` (ASS captions + ffmpeg) ki jagah ek motion-graphics reel banata hai: 8 scenes, word-by-word captions, har din alag template. Purani files jaisi thi waisi hain; sirf nayi files joDi gayi hain.

## Naye files
```
motion-engine/
  content/bank.json                 # content bank (12 items: personality / dua / fact)
  islamic_config.json               # handle, speed, mix, dedupe, music
  scripts/build_islamic_reel.py     # item+template chunna, Gemini voice, word timing, timeline
  scripts/qa_video.py               # render ke baad QA gate
  scripts/post_islamic.py           # Instagram upload + history
  scripts/preview_sheet.py          # local preview (nakli voice, stills ki sheet)
  src/IslamicReel.tsx               # main composition
   src/islamic/themes.ts             # 8 templates (palette, pattern, card, caption, transition)
   src/islamic/TopicArt.tsx          # topic-matched SVG emblems (dua, dargah, taj, minar, gateway, book, music...)
  src/islamic/Background.tsx        # Islamic geometric patterns (sirf shapes)
  src/islamic/Visuals.tsx           # layouts: hook, monogram, number, list, steps, timeline, quote, arabic, question, cta
  src/islamic/Captions.tsx          # word-by-word captions (4 styles)
  src/data/timeline.islamic.generated.json   # build script ise har run mein overwrite karta hai
  public/fonts/                     # Poppins + Amiri (repo ke andar, OFL licence)
.github/workflows/islamic_reel.yml  # daily workflow
```
`src/Root.tsx` mein `IslamicReel` composition register hui hai.

## Video ka structure (40-45 sec, 1080x1920, 50fps)
1 Hook → 2-6 (item ke 5 beats) → 7 Sawaal (engagement) → 8 CTA (save/share/follow).
Upar progress bar + scene badge, neeche ticker; captions IG safe zone ke andar.
Har boli gayi line (beat) ka apna topic, template, background-watermark aur topic-emblem/logo; beat ke andar ~2s par clean topic-focus page badalta hai, koi continuous hila-dula/rotation effect nahi.
Caption alag floating text nahi: template ke andar card style mein, topic logo ke saath, aur jaise-jaise shabd bole jaate hain colour hota jaata hai.
Voice ek hi lagataar Gemini TTS track mein banti hai (scene-to-scene hiss/breath artifacts nahi).

## Template rotation
`themes.ts` mein 8 templates hain. `TopicArt.tsx` har beat ke topic se emblem aur template chunta hai (dua, dargah, taj, minar, gateway, book, music...), aur `IslamicReel.tsx` har beat par dark/light palette alternate karta hai. Pichhle 5 posts mein jo base template use hua wo nahi (`data/islamic_history.json`). Naya template: `themes.ts` mein ek entry joDo, bas.

## Content jodna (bank.json)
Har item: `id, kind (personality|dua|fact), lane, hook, beats (EXACTLY 5), question, hashtags, reviewed`.
- `say` = voiceover, Roman Hinglish. Arabic script `say` mein nahi (script validate karta hai).
- Arabic sirf `ui.type = "arabic"` mein, exact text, saath mein `source` (Surah:ayat ya hadees collection + number).
- Kisi insaan ki tasveer nahi: personalities ke liye initials wala monogram.
- **Sab 12 items abhi `reviewed: false` hain.** Live karne se pehle har item ke tathya (dates, naam, ayat/hadees ka reference aur Arabic text) khud ya kisi aalim se verify karo, phir `reviewed: true` karo. `REQUIRE_REVIEWED=1` (ya repo variable) set karoge to sirf reviewed items hi banenge.

## Local test
```bash
pip install -r requirements.txt
cd motion-engine && npm install && cd ..
python motion-engine/scripts/preview_sheet.py d-hasana maroon-gold      # nakli voice, 8 stills ki sheet
python motion-engine/scripts/build_islamic_reel.py --fake-tts           # timeline + nakli voice
cd motion-engine && npm run islamic:studio                              # Remotion Studio mein dekho
```
Asli voice ke liye `GEMINI_API_KEY` env chahiye (`--fake-tts` ki video kabhi upload nahi hoti).

## GitHub Actions
Workflow: *Islamic Motion Reel*. Pehli baar `workflow_dispatch` se chalao (dry_run=true, approval=manual), artifact `islamic-reel` mein video + sheet dekho.
- Schedule par default `APPROVAL_MODE=manual` (post nahi hota). Pehle ~10 videos dekhne ke baad repo variable `APPROVAL_MODE=auto` set karo.
- Secrets: `GEMINI_API_KEY`, (`GEMINI_API_KEY2`), `IG_USER_ID`, `IG_ACCESS_TOKEN`.
- QA fail hua to upload nahi hota.

## QA gate (`qa_video.py`)
1080x1920 / 50fps / H.264 / AAC / 40-45s (38-46s allowed); har second ki frame khaali ya ek-rang to nahi; audio silent nahi aur 2s se lamba silence nahi; contact sheet `islamic_reel.sheet.jpg`.

## Jaanne wali baatein
- Voice ki word-timing shabd ki lambai se andaza hoti hai (Gemini TTS word timestamps nahi deta); captions thoDe aage-peechhe ho sakte hain. Zyada exact chahiye to forced alignment (jaise whisper) baad mein jod sakte ho.
- Quran ki ayat TTS se nahi padhwai jaati. Arabic sirf text mein dikhta hai; awaaz Hinglish mein matlab batati hai.
- Music default band (`music: none`). `MUSIC=ambient` se halki ambient bed.
