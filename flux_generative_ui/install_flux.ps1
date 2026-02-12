
# Create ComfyUI directory
if (-not (Test-Path "ComfyUI")) {
    Write-Host "Cloning ComfyUI..."
    git clone https://github.com/comfyanonymous/ComfyUI.git
}
else {
    Write-Host "ComfyUI already exists. Skipping clone."
}

# Define model paths
$baseModelPath = "ComfyUI\models\unet"
$loraPath = "ComfyUI\models\loras"
$vaePath = "ComfyUI\models\vae"
$clipPath = "ComfyUI\models\clip"

# Create directories if they don't exist
New-Item -ItemType Directory -Force -Path $baseModelPath | Out-Null
New-Item -ItemType Directory -Force -Path $loraPath | Out-Null
New-Item -ItemType Directory -Force -Path $vaePath | Out-Null
New-Item -ItemType Directory -Force -Path $clipPath | Out-Null

# Function to download file if not exists
function Download-File {
    param (
        [string]$Url,
        [string]$Destination
    )
    if (-not (Test-Path $Destination)) {
        Write-Host "Downloading $(Split-Path $Destination -Leaf)..."
        Invoke-WebRequest -Uri $Url -OutFile $Destination
        Write-Host "Download complete: $Destination"
    }
    else {
        Write-Host "File already exists: $Destination"
    }
}

# 1. Download Flux Schnell Base Model (fp8 for speed/size balance, or full if user has space)
# Using fp8 scaled version is often better for consumer GPUs, but let's stick to the official safetensors from BFL or a known Quant.
# Let's use the official nightly or fp8 GGUF if available, but for ComfyUI native support, the UNET format is preferred.
# We will download the fp8 unet which is much smaller (~12GB vs 23GB) and runs faster.
# Actually, the 'official' flux1-schnell.safetensors is often loaded as a checkpoint, BUT for ComfyUI newer workflows, it's often split into UNET/CLIP/VAE.
# Let's download the full checkpoint for simplicity as ComfyUI supports it easily.
# URL: https://huggingface.co/black-forest-labs/FLUX.1-schnell/resolve/main/flux1-schnell.safetensors
# Wait, flux1-schnell.safetensors (23GB) is huge.
# Kijai's fp8 version is very popular: https://huggingface.co/Kijai/flux-fp8/resolve/main/flux1-schnell-fp8.safetensors (~12GB)
# This is much better for most users.

$fluxUrl = "https://huggingface.co/Kijai/flux-fp8/resolve/main/flux1-schnell-fp8.safetensors"
$fluxDest = "ComfyUI\models\checkpoints\flux1-schnell-fp8.safetensors"
# Ensure checkpoints dir exists
New-Item -ItemType Directory -Force -Path "ComfyUI\models\checkpoints" | Out-Null
Download-File -Url $fluxUrl -Destination $fluxDest

# 2. Download Lustly LoRA
$loraUrl = "https://huggingface.co/lustlyai/Flux_Lustly.ai_Uncensored_nsfw_v1/resolve/main/flux_lustly-ai_v1.safetensors"
$loraDest = "$loraPath\flux_lustly-ai_v1.safetensors"
Download-File -Url $loraUrl -Destination $loraDest

# 3. Download Flux Uncensored V2 LoRA
$uncensoredUrl = "https://huggingface.co/enhanceaiteam/Flux-Uncensored-V2/resolve/main/lora.safetensors"
$uncensoredDest = "$loraPath\flux_uncensored_v2_lora.safetensors"
Download-File -Url $uncensoredUrl -Destination $uncensoredDest

# 4. Download CLIP/VAE (if not included in checkpoint, though standard checkpoint usually has them, the fp8 might not?)
# Kijai's fp8 unet usually needs separate clip/vae if it's just the UNET. 
# The file 'flux1-schnell-fp8.safetensors' from Kijai is usually a CHECKPOINT that contains everything or just UNET?
# Checking Kijai's repo: "flux1-schnell-fp8.safetensors" is usually a checkpoint.
# BUT, standard ComfyUI installation might need `t5xxl_fp16.safetensors` or `clip_l.safetensors` if the checkpoint doesn't have them embedded or if we use the UNET loader.
# To be safe, let's download the T5 and CLIP models as they are often needed for Flux.
# T5 is large (4GB+ for fp8, 9GB for fp16).
# Let's assume the user might need them.
# Download CLIP-L (small)
Download-File -Url "https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors" -Destination "$clipPath\clip_l.safetensors"

# Download T5XXL (fp8)
Download-File -Url "https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors" -Destination "$clipPath\t5xxl_fp8_e4m3fn.safetensors"

# Download VAE
Download-File -Url "https://huggingface.co/black-forest-labs/FLUX.1-schnell/resolve/main/ae.safetensors" -Destination "$vaePath\ae.safetensors"

Write-Host "Installation Complete. You can run ComfyUI using running the .bat file inside the ComfyUI folder."
