$url = "https://huggingface.co/Kijai/flux-fp8/resolve/main/flux1-schnell-fp8-e4m3fn.safetensors"
$dest = "C:\Users\raksh\Desktop\english\flux_generative_ui\ComfyUI\models\checkpoints\flux1-schnell-fp8-e4m3fn.safetensors"

Write-Host "Starting download of Flux Schnell FP8..."
try {
    # Using .NET WebClient for potentially better performance/stability than Invoke-WebRequest default
    $webClient = New-Object System.Net.WebClient
    $webClient.DownloadFile($url, $dest)
    Write-Host "Download complete."
}
catch {
    Write-Host "Download failed: $_"
    exit 1
}
