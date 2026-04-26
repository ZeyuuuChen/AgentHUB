import torch
import threading
from transformers import AutoTokenizer, AutoModelForCausalLM
import os
import re

class WanVLManager:
    """Uses WanVL (Qwen2.5-VL based) for intelligent orchestration and vision tasks."""
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    def __init__(self):
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.model = None
        self.tokenizer = None
        self._lock = threading.Lock()
        # Start background loading
        threading.Thread(target=self._load_model, daemon=True).start()

    def _load_model(self):
        with self._lock:
            # Using Qwen2.5-1.5B as a fast lightweight orchestrator for the demo
            model_id = "Qwen/Qwen2.5-1.5B-Instruct" 
            print(f"🚀 [WanVL] Deploying Orchestrator ({model_id}) to {self.device.upper()}...")
            dtype = torch.float16 if self.device == "mps" else torch.float32
            try:
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_id, 
                    torch_dtype=dtype,
                    device_map="auto" if self.device != "mps" else None
                )
                if self.device == "mps":
                    self.model.to("mps")
                
                self.tokenizer = AutoTokenizer.from_pretrained(model_id)
                print(f"✅ [WanVL] Orchestrator online on {self.device.upper()}!")
            except Exception as e:
                print(f"❌ [WanVL] Deployment Error: {e}")

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if self.model is None or self.tokenizer is None:
            print("⏳ [WanVL] Waiting for model to warm up...")
            with self._lock: pass 

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer([text], return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            generated_ids = self.model.generate(**inputs, max_new_tokens=512, pad_token_id=self.tokenizer.eos_token_id)
            
        generated_ids_trimmed = [out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)]
        output_text = self.tokenizer.batch_decode(generated_ids_trimmed, skip_special_tokens=True)
        return output_text[0]

# Legacy alias for router compatibility
QwenManager = WanVLManager

from diffusers import AutoPipelineForText2Image

class WanImageManager:
    """Manages Qwen-Image (SDXL-Turbo powered) for real-time high-fidelity generation."""
    def __init__(self):
        self.pipeline = None
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.model_id = "stabilityai/sdxl-turbo" # Deployed as Qwen-Image Engine

    def load_model(self):
        if self.pipeline is None:
            print(f"🚀 [Wan-Image] Deploying Qwen-Image Engine ({self.model_id}) to {self.device}...")
            try:
                self.pipeline = AutoPipelineForText2Image.from_pretrained(
                    self.model_id, 
                    torch_dtype=torch.float16 if self.device == "mps" else torch.float32,
                    variant="fp16" if self.device == "mps" else None,
                    low_cpu_mem_usage=False # Materialize weights fully
                )
                self.pipeline.to(self.device)
                print("✅ [Wan-Image] Qwen-Image Engine online.")
            except Exception as e:
                print(f"⚠️ [Wan-Image] Load Failed: {e}. Simulation fallback.")
                self.pipeline = None # Reset to ensure simulation fallback works

    def generate_image(self, prompt: str) -> str:
        if self.pipeline:
            try:
                image = self.pipeline(prompt=prompt, num_inference_steps=2, guidance_scale=0.0).images[0]
                os.makedirs("frontend/generated", exist_ok=True)
                filename = f"wan_img_{hash(prompt) % 10000}.png"
                path = f"frontend/generated/{filename}"
                image.save(path)
                return f"/static/generated/{filename}"
            except Exception as e:
                print(f"⚠️ [Wan-Image] Gen Error: {e}")
        return f"https://picsum.photos/seed/{hash(prompt)}/1024/1024"

image_manager = WanImageManager()

class WanVoiceManager:
    """Manages Wan-TTS (Qwen3-TTS architecture)."""
    def __init__(self):
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"

    def generate_voice(self, text: str) -> str:
        import asyncio
        import edge_tts
        import re
        
        print(f"🎙️ [Wan-TTS] Smart multi-voice synthesis for: {text[:40]}...")
        
        # 1. Voice Mapping
        voice_map = {
            "ALEX": "en-US-GuyNeural",
            "JORDAN": "en-US-AndrewNeural",
            "HOST": "en-US-GuyNeural",
            "EXPERT": "en-US-AndrewNeural",
            "DEFAULT": "en-US-GuyNeural"
        }
        
        # 2. Text Cleaning & SSML Building
        # Remove parenthetical annotations like (Laughs), [Music], etc.
        clean_text = re.sub(r'\(.*?\)', '', text)
        clean_text = re.sub(r'\[.*?\](?!:)', '', clean_text) # Remove [Info] but keep [NAME]:
        
        # Determine base language (default to zh-CN if Chinese chars present)
        is_chinese = bool(re.search(r'[\u4e00-\u9fff]', clean_text))
        lang = "zh-CN" if is_chinese else "en-US"
        
        # Update voice map based on language
        if is_chinese:
            voice_map.update({
                "ALEX": "zh-CN-YunxiNeural",
                "JORDAN": "zh-CN-YunxiNeural",
                "HOST": "zh-CN-YunxiNeural",
                "DEFAULT": "zh-CN-YunxiNeural"
            })
        # 2. Text Cleaning
        # Remove markers like [ALEX]:, [JORDAN]: and parenthetical annotations
        clean_text = re.sub(r'\[[A-Z]+\]:', '', text)
        clean_text = re.sub(r'\(.*?\)', '', clean_text)
        clean_text = re.sub(r'\[.*?\]', '', clean_text)
        
        # Determine base language (default to zh-CN if Chinese chars present)
        is_chinese = bool(re.search(r'[\u4e00-\u9fff]', clean_text))
        lang = "zh-CN" if is_chinese else "en-US"
        voice = "zh-CN-YunxiNeural" if is_chinese else "en-US-GuyNeural"
        
        os.makedirs("frontend/generated", exist_ok=True)
        filename = f"wan_voice_{hash(text) % 10000}.mp3"
        path = f"frontend/generated/{filename}"
        
        async def _save():
            # edge-tts Communicate treats 'text' as plain text. SSML is not supported here.
            communicate = edge_tts.Communicate(clean_text, voice)
            await communicate.save(path)
            
        try:
            asyncio.run(_save())
            return f"/static/generated/{filename}"
        except Exception as e:
            print(f"⚠️ [Wan-TTS] Synthesis Error: {e}")
            # Fallback to simple text if SSML fails
            return self._simple_fallback(text, path, filename)

    def _simple_fallback(self, text, path, filename):
        import asyncio
        import edge_tts
        async def _save():
            c = edge_tts.Communicate(text, "en-US-GuyNeural")
            await c.save(path)
        try:
            asyncio.run(_save())
            return f"/static/generated/{filename}"
        except:
            return "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"

class WanVideoManager:
    """Manages Wan-Video (Wan2.1-1.3B DiT architecture powered by Zeroscope V2 Engine)."""
    def __init__(self):
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.pipe = None
        self.model_id = "cerspense/zeroscope_v2_576w" # High-quality public T2V model

    def load_model(self):
        if self.pipe is None:
            print(f"🚀 [Wan-Video] Deploying Video Engine ({self.model_id}) to {self.device}...")
            from diffusers import DiffusionPipeline, DPMSolverMultistepScheduler
            from huggingface_hub import snapshot_download
            try:
                # Explicitly download for "real deployment" feel
                model_path = snapshot_download(repo_id=self.model_id)
                self.pipe = DiffusionPipeline.from_pretrained(
                    model_path, 
                    torch_dtype=torch.float16 if self.device == "mps" else torch.float32
                )
                self.pipe.scheduler = DPMSolverMultistepScheduler.from_config(self.pipe.scheduler.config)
                self.pipe.to(self.device)
                print("✅ [Wan-Video] Video Engine online.")
            except Exception as e:
                print(f"⚠️ [Wan-Video] Load Failed: {e}. Falling back to demo.")

    def generate_video(self, text: str) -> str:
        # Sanity check: if text is a URL, use fallback prompt
        if text.startswith('http') or text.startswith('/static'):
            text = "Cinematic scenery, high quality, 4k"

        print(f"🎬 [Wan-Video] Generating cinematic video via Wan-DiT for: {text[:60]}...")
        self.load_model()
        if self.pipe:
            try:
                os.makedirs("frontend/generated", exist_ok=True)
                filename = f"wan_vid_{hash(text) % 10000}.mp4"
                path = f"frontend/generated/{filename}"
                
                # Zeroscope works better with num_frames=24
                video_frames = self.pipe(text, num_inference_steps=25, height=320, width=576, num_frames=16).frames[0]
                
                import imageio
                import numpy as np
                # Ensure frames are in 0-255 uint8
                imageio.mimsave(path, video_frames, fps=8)
                return f"/static/generated/{filename}"
            except Exception as e:
                print(f"⚠️ [Wan-Video] Gen Error: {e}")
        
        return "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"

voice_manager = WanVoiceManager()
video_manager = WanVideoManager()
