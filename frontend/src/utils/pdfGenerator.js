import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';

export const generatePDF = (scanId, findings) => {
  if (!findings || findings.length === 0) {
      alert("No findings to export.");
      return;
  }
  const doc = new jsPDF();
  
  doc.setFontSize(20);
  doc.text('AutoStrike V1.0 - Vulnerability Report', 14, 22);
  
  doc.setFontSize(12);
  doc.text(`Scan ID: ${scanId}`, 14, 32);
  doc.text(`Total Findings: ${findings.length}`, 14, 40);
  
  const tableColumn = ["Severity", "Title", "Endpoint", "Tools"];
  const tableRows = [];
  
  findings.forEach(f => {
    const findingData = [
      f.severity,
      f.title,
      f.endpoint,
      f.source_tools.join(', ')
    ];
    tableRows.push(findingData);
  });
  
  autoTable(doc, {
    head: [tableColumn],
    body: tableRows,
    startY: 50,
    theme: 'grid',
    headStyles: { fillColor: [15, 23, 42] },
    didParseCell: function(data) {
        if (data.section === 'body' && data.column.index === 0) {
            const sev = data.cell.raw ? data.cell.raw.toUpperCase() : '';
            if (sev === 'CRITICAL') data.cell.styles.textColor = [220, 38, 38];
            else if (sev === 'HIGH') data.cell.styles.textColor = [234, 88, 12];
            else if (sev === 'MEDIUM') data.cell.styles.textColor = [202, 138, 4];
            else if (sev === 'LOW') data.cell.styles.textColor = [37, 99, 235];
        }
    }
  });

  doc.save(`AutoStrike_Report_${scanId}.pdf`);
}
