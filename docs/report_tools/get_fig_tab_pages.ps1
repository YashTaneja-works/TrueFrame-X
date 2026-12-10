$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $docxPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Black_Book_Final_Report.docx"
    $doc = $word.Documents.Open($docxPath)
    Write-Host "--- FIGURES ---"
    foreach ($p in $doc.Paragraphs) {
        $txt = $p.Range.Text.Trim()
        if ($txt -match "^Figure (\d+\.\d+):") {
            $pg = $p.Range.Information(1)
            Write-Host "$($matches[1]) -> $pg"
        }
    }
    Write-Host "--- TABLES ---"
    foreach ($p in $doc.Paragraphs) {
        $txt = $p.Range.Text.Trim()
        if ($txt -match "^Table (\d+\.\d+):") {
            $pg = $p.Range.Information(1)
            Write-Host "$($matches[1]) -> $pg"
        }
    }
    $doc.Close([ref]$false)
} catch {
    Write-Host "Error: $_"
} finally {
    $word.Quit()
}
