$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $docxPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Log_Book_Weeks_1_to_15.docx"
    $pdfPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Log_Book_Weeks_1_to_15.pdf"
    $doc = $word.Documents.Open($docxPath)
    $wdFormatPDF = 17
    $doc.SaveAs([ref]$pdfPath, [ref]$wdFormatPDF)
    $doc.Close()
    Write-Host "Log Book PDF successfully created at $pdfPath"
} catch {
    Write-Error $_
} finally {
    $word.Quit()
}
