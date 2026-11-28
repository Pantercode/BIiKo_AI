# BiKô Aí: sobe tudo para demonstração local (Windows).
# Uso (na pasta do projeto):  powershell -ExecutionPolicy Bypass -File .\iniciar-demo.ps1
# Para recriar os dados de demonstração do zero:  .\iniciar-demo.ps1 -Zerar

param([switch]$Zerar)

$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
$back = Join-Path $raiz "backend"
$py = Join-Path $back ".venv\Scripts\python.exe"

Write-Host "`n== BiKô Aí: preparando a demonstração ==`n" -ForegroundColor Cyan

# 1) Backend: ambiente Python e dependências
if (-not (Test-Path $py)) {
    Write-Host "Criando ambiente Python..."
    python -m venv (Join-Path $back ".venv")
    & $py -m pip install -q -r (Join-Path $back "requirements.txt")
}
if (-not (Test-Path (Join-Path $back ".env"))) {
    Copy-Item (Join-Path $back ".env.example") (Join-Path $back ".env")
    Write-Host "Criei backend\.env a partir do exemplo. Cole sua GEMINI_API_KEY nele para ligar a IA." -ForegroundColor Yellow
}

# 2) Banco com dados de demonstração (inclui o robô da CBO baixando todas as profissões)
$db = Join-Path $back "bikoai.db"
if ($Zerar -and (Test-Path $db)) { Remove-Item $db }
if (-not (Test-Path $db)) {
    Write-Host "Criando banco com dados de demonstração e baixando as profissões da CBO..."
    Push-Location $back; & $py -m scripts.seed; Pop-Location
}

# 3) Dependências do portal e do app
foreach ($pasta in @("empresa-web", "mobile")) {
    if (-not (Test-Path (Join-Path $raiz "$pasta\node_modules"))) {
        Write-Host "Instalando dependências de $pasta..."
        Push-Location (Join-Path $raiz $pasta); npm install --no-audit --no-fund; Pop-Location
    }
}

# 4) Sobe cada parte numa janela própria
function Abrir($titulo, $pasta, $comando) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$host.UI.RawUI.WindowTitle='$titulo'; Set-Location '$pasta'; $comando"
}
Abrir "BiKô Aí · API" $back "& '$py' -m uvicorn app.main:app --reload --port 8000"
Abrir "BiKô Aí · Worker (prazos + robô D-1)" $back "& '$py' -m scripts.worker --loop"
Abrir "BiKô Aí · Portal das empresas" (Join-Path $raiz "empresa-web") "npm run dev"
Abrir "BiKô Aí · App do colaborador" (Join-Path $raiz "mobile") "npx expo start --web --port 8081"

Write-Host "`nAguardando os servidores subirem..." -ForegroundColor Cyan
Start-Sleep -Seconds 12
Start-Process "http://localhost:5173"
Start-Process "http://localhost:8081"
Start-Process "http://localhost:8000/docs"

Write-Host @"

Pronto! Abri no navegador:
  Portal das empresas (computador): http://localhost:5173
  App do colaborador (Android/iPhone, versão navegador): http://localhost:8081
  API e documentação interativa: http://localhost:8000/docs

Contas de demonstração (senha de todas: bikoai123):
  empresa@bikoai.dev   Supermercado Bom Preço (portal)
  admin@bikoai.dev     Equipe BiKô Aí / painel de operação (portal)
  ana@bikoai.dev       Ana Souza, colaboradora (app)
  bruno@bikoai.dev     Bruno Lima, colaborador (app)

No celular de verdade: instale o app "Expo Go", e escaneie o QR Code que aparece
na janela "App do colaborador" (celular e computador na mesma rede Wi-Fi).
"@ -ForegroundColor Green
