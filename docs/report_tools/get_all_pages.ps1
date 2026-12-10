$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $docxPath = "d:\Capstone Project\docs\reports\TrueFrame_X_Black_Book_Final_Report.docx"
    $doc = $word.Documents.Open($docxPath)
    $targets = @(
        "Chapter 1", "1.1 Background", "1.2 Motivation", "1.3 Problem", "1.4 Salient", "1.5 Organization",
        "Chapter 2", "2.1 Introduction", "2.2 Exhaustive",
        "Chapter 3", "3.1 Block Diagram", "3.2 Hardware Description", "3.3 Software Description",
        "Chapter 4", "4.1 Thorough Evaluation", "4.2 Inferences",
        "Chapter 5", "5.1 Advantages", "5.2 Limitations", "5.3 Applications",
        "Chapter 6", "Future Scope",
        "REFERENCES",
        "Appendix A:", "Appendix B:", "Appendix C:", "Appendix D:"
    )
    foreach ($p in $doc.Paragraphs) {
        $txt = $p.Range.Text.Trim()
        foreach ($t in $targets) {
            if ($txt.StartsWith($t)) {
                $pg = $p.Range.Information(1)
                Write-Host "$t -> $pg"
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
