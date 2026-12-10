$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open("d:\Capstone Project\TrueFrame_X_Capstone_Interim_Report.docx")
$targets = @("Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5", "Chapter 6", "References", "Appendix A")
foreach ($p in $doc.Paragraphs) {
    $txt = $p.Range.Text.Trim()
    foreach ($t in $targets) {
        if ($txt -eq $t) {
            $pageNum = $p.Range.Information(3)
            Write-Host "$txt starts on page: $pageNum"
        }
    }
}
$totalPages = $doc.ComputeStatistics(2)
Write-Host "Total Pages: $totalPages"
$doc.Close()
$word.Quit()
