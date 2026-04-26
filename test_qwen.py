import torch
from transformers import AutoModelForCausalLM, AutoProcessor

print("Loading processor...")
try:
    processor = AutoProcessor.from_pretrained("Qwen/Qwen3-VL-2B-Instruct", trust_remote_code=True)
    print("Processor loaded!")
except Exception as e:
    print(f"Error loading processor: {e}")

