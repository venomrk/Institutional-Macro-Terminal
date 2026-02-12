$baseModel = "ComfyUI\models\checkpoints\flux1-schnell-fp8-e4m3fn.safetensors"
$lora1 = "ComfyUI\models\loras\flux_lustly-ai_v1.safetensors"
$lora2 = "ComfyUI\models\loras\flux_uncensored_v2_lora.safetensors"

Write-Host "Checking installation status..."

if (Test-Path $baseModel) {
    $size = (Get-Item $baseModel).Length / 1GB
    Write-Host "Base Model: Found ($([math]::Round($size, 2)) GB)"
}
else {
    Write-Host "Base Model: MISSING (Downloading...)"
}

if (Test-Path $lora1) {
    Write-Host "Lustly LoRA: Found"
}
else {
    Write-Host "Lustly LoRA: MISSING"
}

if (Test-Path $lora2) {
    Write-Host "Uncensored V2 LoRA: Found"
}
else {
    Write-Host "Uncensored V2 LoRA: MISSING (Downloading...)"
}

Write-Host "`nTo run the generator:"
Write-Host "1. Wait for downloads to finish."
Write-Host "2. Run 'ComfyUI\run_nvidia_gpu.bat'"
Write-Host "3. Drag 'workflow_flux_lustly.json' or 'workflow_flux_uncensored_v2.json' into the window."
