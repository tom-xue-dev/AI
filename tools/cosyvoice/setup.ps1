param([switch]$Cpu)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.runtime'
$source = Join-Path $runtime 'CosyVoice'
$venv = Join-Path $runtime 'venv'
$python = Join-Path $venv 'Scripts/python.exe'
$revision = '074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc'

function Invoke-Checked {
    $command = $args[0]
    $arguments = $args[1..($args.Count - 1)]
    & $command @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$command failed with exit code $LASTEXITCODE"
    }
}

New-Item -ItemType Directory -Force $runtime | Out-Null
if (-not (Test-Path (Join-Path $source '.git'))) {
    Invoke-Checked git init $source
    Invoke-Checked git -C $source remote add origin 'https://github.com/FunAudioLLM/CosyVoice.git'
}
Invoke-Checked git -C $source fetch --depth 1 origin $revision
Invoke-Checked git -C $source checkout --detach $revision
Invoke-Checked git -C $source submodule update --init --recursive --depth 1

if (-not (Test-Path $python)) {
    Invoke-Checked python -m venv $venv
}
$torchVariant = if ($Cpu) { 'cpu' } else { 'cu126' }
Invoke-Checked $python -m pip install --index-url "https://download.pytorch.org/whl/$torchVariant" "torch==2.10.0+$torchVariant" "torchaudio==2.10.0+$torchVariant"
Invoke-Checked $python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')

$modelPath = Join-Path $runtime 'model'
$download = @'
import sys
from huggingface_hub import snapshot_download

snapshot_download(
    "FunAudioLLM/CosyVoice-300M-SFT",
    revision="fbb71de2afe387ed854eebd80b9f3d078c6b9869",
    local_dir=sys.argv[1],
    allow_patterns=["cosyvoice.yaml", "*.pt", "campplus.onnx", "speech_tokenizer_v1.onnx"],
)
'@
$env:HF_HUB_DISABLE_XET = '1'
$download | & $python - $modelPath
if ($LASTEXITCODE -ne 0) {
    throw "CosyVoice model download failed with exit code $LASTEXITCODE"
}
