$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $docxPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Black_Book_Final_Report.docx"
    $pdfPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Black_Book_Final_Report.pdf"
    $doc = $word.Documents.Open($docxPath)
    $totalPages = $doc.ComputeStatistics(2)
    Write-Host "Total Pages: $totalPages"
    
    $targets = @("Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5", "Chapter 6", "REFERENCES", "Appendix A")
    foreach ($p in $doc.Paragraphs) {
        $txt = $p.Range.Text.Trim()
        foreach ($t in $targets) {
            if ($txt -eq $t) {
                $pageNum = $p.Range.Information(3)
                Write-Host "$txt starts on page: $pageNum"
            }
        }
    }
    
    $wdExportFormatPDF = 17
    $doc.ExportAsFixedFormat($pdfPath, $wdExportFormatPDF)
    Write-Host "PDF exported successfully to: $pdfPath"
    $doc.Close([ref]$false)
} catch {
    Write-Host "Error: $_"
} finally {
    $word.Quit()
}
