"""Make a voiced, captioned vertical video from script.json. Voice length decides scene length, so sound and picture always match."""
import json, os, subprocess, sys, asyncio, math
from multiprocessing import Pool
import visuals

OUT = "output"; LEAD = 0.5; TAIL = 0.7; MIN_SCENE = 4.0

def probe(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],capture_output=True,text=True,check=True)
    return float(r.stdout.strip())

def tts(text, voice, rate, path):
    if os.environ.get("FAKE_TTS"):  # offline test only: a quiet tone whose length follows the text
        d = max(2.0, len(text) / 14.0)
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"sine=frequency=220:duration={d}","-af","volume=0.05",path],check=True)
        return
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(path))

def render(si):
    visuals.render_scene(si)

def main():
    cfg = json.load(open("script.json", encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True); os.chdir(OUT)
    scenes, durs = cfg["scenes"], []
    for i, sc in enumerate(scenes):
        tts(sc["voice"], cfg["voice"], cfg.get("rate", "+0%"), f"v{i}.mp3")
        durs.append(max(MIN_SCENE, round((LEAD + probe(f"v{i}.mp3") + TAIL) * 30) / 30))
    print("scene seconds:", durs, "total", round(sum(durs), 1))
    visuals.set_scenes([(durs[i], s["hi"], s["en"], s["kind"]) for i, s in enumerate(scenes)])
    with Pool(max(1, os.cpu_count() or 1)) as p: p.map(render, range(len(scenes)))
    for i, d in enumerate(durs):  # voice starts after the fade-in, silence pads to the scene length
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f"v{i}.mp3","-af",f"adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad,aresample=44100","-ac","2","-t",str(d),f"a{i}.wav"],check=True)
    open("v.txt","w").write("".join(f"file 's{i}.mp4'\n" for i in range(len(scenes))))
    open("a.txt","w").write("".join(f"file 'a{i}.wav'\n" for i in range(len(scenes))))
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","v.txt","-c","copy","silent.mp4"],check=True)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","a.txt","-c","copy","voice.wav"],check=True)
    final = cfg.get("title", "video").replace(" ", "_") + ".mp4"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i","silent.mp4","-i","voice.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest",final],check=True)
    print("done:", final, round(probe(final), 1), "sec")

if __name__ == "__main__": main()
