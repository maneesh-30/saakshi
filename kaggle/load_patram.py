# Loads Patram 1.5 on a Kaggle notebook with GPU T4 x2, Internet on, and a Hugging Face token in Secrets as HF_TOKEN.
# Makes "readers": one ask(image, prompt, limit) function per GPU. Skipped if Patram is already loaded.
import os
if "readers" not in globals():
    print("1 of 3: installing what Patram needs (about a minute)", flush=True)
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "accelerate", "einops", "bitsandbytes"], check=True)
    import torch
    gpus = torch.cuda.device_count()
    if gpus == 0:
        raise SystemExit("No GPU found. In the notebook settings choose Accelerator = GPU T4 x2, then run again.")
    print("GPUs:", [torch.cuda.get_device_name(i) for i in range(gpus)])
    print("2 of 3: loading Patram (about 16 GB, so several minutes)", flush=True)
    import time
    def get_token():
        """Reads the token from Kaggle or Colab Secrets. It is never printed or saved."""
        try:
            from kaggle_secrets import UserSecretsClient
            return UserSecretsClient().get_secret("HF_TOKEN")
        except Exception: pass
        try:
            from google.colab import userdata
            return userdata.get("HF_TOKEN")
        except Exception: pass
        raise SystemExit("HF_TOKEN not found. Kaggle: Add-ons > Secrets, add HF_TOKEN and tick the box to attach it to this notebook.")
    os.environ["HF_TOKEN"] = get_token()
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    MODEL, REVISION = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"

    def load(gpu):
        kw = dict(revision=REVISION, trust_remote_code=True)
        processor = AutoProcessor.from_pretrained(MODEL, **kw)
        small = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16,
                                   bnb_4bit_use_double_quant=True, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"])
        model = AutoModelForImageTextToText.from_pretrained(MODEL, device_map={"": gpu}, torch_dtype=torch.float16, quantization_config=small, **kw).eval()
        def ask(image, prompt, limit=900):
            text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
            x = processor(text=text, images=[image], return_tensors="pt").to(model.device)
            with torch.inference_mode(): y = model.generate(**x, max_new_tokens=limit, do_sample=False)
            return processor.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
        return ask
    t = time.time(); readers = [load(i) for i in range(gpus)]
    print(f"Patram is ready on {len(readers)} GPU(s) after {(time.time() - t) / 60:.1f} minutes")
