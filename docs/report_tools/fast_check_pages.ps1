$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open("d:\Capstone Project\TrueFrame_X_Capstone_Interim_Report.docx")
    $totalPages = $doc.ComputeStatistics(2)
    Write-Host "Total Pages: $totalPages"

    $targets = @("Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5", "Chapter 6", "References", "Appendix A")
    foreach ($t in $targets) {
        $find = $doc.Content.Find
        $find.ClearFormatting()
        $find.Text = $t
        $find.MatchWholeWord = $true
        if ($find.Execute()) {
            $pageNum = $find.Parent.Information(3)
            Write-Host "$t starts on page: $pageNum"
        }
    }

    # Export PDF directly
    $pdfPath = "d:\Capstone Project\TrueFrame_X_Capstone_Interim_Report.pdf"
    $doc.SaveAs([ref]$pdfPath, [ref]17)
    Write-Host "Exported PDF to: $pdfPath"
}
finally {
    if ($doc) { $doc.Close([ref]$false) }
    $word.Quit()
}
