$loraPath = "C:\Users\raksh\Desktop\english\flux_generative_ui\ComfyUI\models\loras"
$uncensoredUrl = "https://huggingface.co/enhanceaiteam/Flux-Uncensored-V2/resolve/main/lora.safetensors"
$uncensoredDest = "$loraPath\flux_uncensored_v2_lora.safetensors"

if (-not (Test-Path $loraPath)) {
    New-Item -ItemType Directory -Force -Path $loraPath | Out-Null
}

if (-not (Test-Path $uncensoredDest)) {
    Write-Host "Downloading Flux Uncensored V2 LoRA..."
    Invoke-WebRequest -Uri $uncensoredUrl -OutFile $uncensoredDest
    Write-Host "Download complete: $uncensoredDest"
} else {
    Write-Host "File already exists: $uncensoredDest"
}
