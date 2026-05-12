export const parseReportWithTags = (text: string): string => {
  if (!text) return "";

  let html = text;

  // Replace <f>...</f> tags
  html = html.replace(
    /<f>(.*?)<\/f>/g,
    '<span style="background-color: #89c4f4; color: #000000; padding: 2px 6px; border-radius: 4px; font-weight: 400;">$1</span>'
  );

  // Replace <ai>...</ai>
  html = html.replace(
    /<ai>(.*?)<\/ai>/g,
    '<span style="background-color: #8A85FF; color: #000000; padding: 2px 6px; border-radius: 4px; font-weight: 400;">$1</span>'
  );

  // Replace <user>...</user>
  html = html.replace(
    /<user>(.*?)<\/user>/g,
    '<span style="background-color: #f6f6f6; color: #000000; padding: 2px 6px; border-radius: 4px; font-weight: 400;">$1</span>'
  );

  html = html.replace(
    /<g>(.*?)<\/g>/g,
    '<span style="background-color: #999999; color: #000000; padding: 2px 6px; border-radius: 4px; font-weight: 400;">$1</span>'
  );

  // Convert newlines to <br> tags
  html = html.replace(/\n/g, "<br>");

  return html;
};

export const pareseInitialTemplateReport = (
  text: string,
  isAgentic: boolean
): string => {
  let report = text;

  if (isAgentic) {
    report = report.replace(/<g>/g, "");
    report = report.replace(/<\/g>/g, "");
  }
  return report;
};

export const normalizeReportTags = (reportText: string): string => {
  return reportText.replace(/<f>/g, "<g>").replace(/<\/f>/g, "</g>");
};

export const highlightCurrentField = (
  reportText: string,
  currentFieldName: string | null
): string => {
  if (!currentFieldName || !reportText) {
    return reportText;
  }

  let normalizedReport = normalizeReportTags(reportText);

  const displayFieldName = currentFieldName;

  const fieldPattern = new RegExp(
    `(${displayFieldName}:\\s*)<g>(.*?)<\\/g>`,
    "gi"
  );

  const highlightedReport = normalizedReport.replace(
    fieldPattern,
    "$1<f>$2</f>"
  );

  return highlightedReport;
};
