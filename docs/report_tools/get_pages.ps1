$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $docxPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Black_Book_Final_Report.docx"
    $doc = $word.Documents.Open($docxPath)
    $targets = @("Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5", "Chapter 6", "REFERENCES", "Appendix A", "Appendix B", "Appendix C", "Appendix D")
    foreach ($t in $targets) {
        foreach ($p in $doc.Paragraphs) {
            $txt = $p.Range.Text.Trim()
            if ($txt -eq $t) {
                $pg = $p.Range.Information(1) # wdActiveEndAdjustedPageNumber
                $phys = $p.Range.Information(3) # wdActiveEndPageNumber
                Write-Host "$t -> Displayed Page: $pg (Physical Page: $phys)"
                break
            }
        }
    }
    $doc.Close([ref]$false)
} catch {
    Write-Host "Error: $_"
} finally {
    $word.Quit()
}
