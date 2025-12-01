import os
import time
import uuid
import torch
from flask import Flask, render_template, request, jsonify, send_file
from moviepy.editor import TextClip, CompositeVideoClip, ColorClip, AudioFileClip
from transformers import pipeline
import scipy.io.wavfile as wavfile
import numpy as np
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'generated'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Carrega o modelo MusicGen (roda uma vez só, depois fica rápido)
device = "cuda" if torch.cuda.is_available() else "cpu"
pipe = pipeline("text-to-audio", model="facebook/musicgen-small", device=device)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    lyrics = data.get("lyrics", "").strip()
    style = data.get("style", "pop").strip()

    if not lyrics:
        return jsonify({"error": "Letra vazia!"}), 400

    # Prompt pro MusicGen (combina letra + estilo)
    prompt = f"{style} music with lyrics: {lyrics}"
    
    try:
        # Gera o áudio (30-60 segundos de música)
        audio = pipe(prompt, max_new_tokens=1000, do_sample=True)  # ~30s de áudio
        audio_array = audio["audio"][0]
        
        # Salva como WAV
        audio_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}.wav")
        wavfile.write(audio_path, rate=audio["sampling_rate"], data=(audio_array * 32767).astype(np.int16))
        
        # Converte pra MP3 se precisar (opcional, mas deixa compatível)
        audio_mp3 = audio_path.replace(".wav", ".mp3")
        # Aqui tu pode usar pydub se quiser MP3, mas WAV funciona no vídeo
        
    except Exception as e:
        return jsonify({"error": f"Erro na geração: {str(e)}"}), 500

    # Cria o vídeo com letra sincronizada
    video_path = create_video_with_lyrics(audio_path, lyrics)

    return jsonify({
        "video_url": f"/download/{os.path.basename(video_path)}",
        "audio_url": f"/download/{os.path.basename(audio_path)}"
    })

def create_video_with_lyrics(audio_path, lyrics):
    audio = AudioFileClip(audio_path)
    duration = audio.duration

    lines = [line.strip() for line in lyrics.split("\n") if line.strip()]
    line_duration = duration / len(lines) if lines else 5

    clips = []
    for i, line in enumerate(lines):
        txt_clip = TextClip(
            line,
            fontsize=70,
            color='white',
            stroke_color='black',
            stroke_width=4,
            font='Arial-Bold',
            size=(1200, None)
        )
        txt_clip = txt_clip.set_position('center').set_duration(line_duration).set_start(i * line_duration)
        clips.append(txt_clip)

    background = ColorClip(size=(1280, 720), color=(10, 10, 30)).set_duration(duration)
    video = CompositeVideoClip([background] + clips)
    video = video.set_audio(audio)

    video_path = audio_path.replace(".wav", ".mp4")
    video.write_videofile(video_path, fps=24, codec="libx264", audio_codec="aac", threads=4, preset="medium")
    
    return video_path

@app.route("/download/<filename>")
def download(filename):
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename), as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)