# ShopSight Development Script for Windows
# This script starts both API and Web servers concurrently

Write-Host "Starting ShopSight in development mode..." -ForegroundColor Cyan
Write-Host ""

# Start API server in a new PowerShell window
$apiJob = Start-Job -ScriptBlock {
    Set-Location "C:\shopsight\apps\api"
    python -m uvicorn main:app --reload --port 8000
}

# Start Web server in a new PowerShell window
$webJob = Start-Job -ScriptBlock {
    Set-Location "C:\shopsight\apps\web"
    npm run dev
}

Write-Host "Services starting..." -ForegroundColor Green
Write-Host "  API: http://localhost:8000" -ForegroundColor Yellow
Write-Host "  Web: http://localhost:5173" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Red
Write-Host ""

# Monitor both jobs and display their output
try {
    while ($true) {
        # Get output from both jobs
        $apiOutput = Receive-Job -Job $apiJob -ErrorAction SilentlyContinue
        $webOutput = Receive-Job -Job $webJob -ErrorAction SilentlyContinue
        
        if ($apiOutput) {
            Write-Host "[API] $apiOutput" -ForegroundColor Blue
        }
        if ($webOutput) {
            Write-Host "[WEB] $webOutput" -ForegroundColor Magenta
        }
        
        # Check if jobs are still running
        $apiState = (Get-Job -Id $apiJob.Id).State
        $webState = (Get-Job -Id $webJob.Id).State
        
        if ($apiState -eq "Failed" -or $webState -eq "Failed") {
            Write-Host "One or more services failed. Check the output above." -ForegroundColor Red
            break
        }
        
        Start-Sleep -Milliseconds 500
    }
}
finally {
    # Clean up jobs on exit
    Write-Host ""
    Write-Host "Stopping services..." -ForegroundColor Yellow
    Stop-Job -Job $apiJob -ErrorAction SilentlyContinue
    Stop-Job -Job $webJob -ErrorAction SilentlyContinue
    Remove-Job -Job $apiJob -Force -ErrorAction SilentlyContinue
    Remove-Job -Job $webJob -Force -ErrorAction SilentlyContinue
    Write-Host "Services stopped." -ForegroundColor Green
}
