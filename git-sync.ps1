Write-Host "--- Sync Git ---"

while($true) {
    $choice = Read-Host "Entree pour Push (ou q pour quitter)"
    
    if ($choice -eq "q") { break }

    $status = git status --porcelain
    if (-not $status) {
        Write-Host "Rien a modifier."
        continue
    }

    git status -s
    $msg = Read-Host "Message du commit"
    if (-not $msg) { $msg = "Mise a jour" }

    git add .
    git commit -m "$msg"
    git push origin main
    
    Write-Host "OK !"
}