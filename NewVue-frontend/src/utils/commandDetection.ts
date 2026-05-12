export const detectNavigationCommand = (text: string): boolean => {
  const navigationPhrases = [
    "move to next field",
    "next field",
    "navigate to next field",
    "go to next field",
    "proceed to next field",
    "move next",
    "next section",
    "proceed next",
    "next",
    "next_field",
    "Click_generate_impression",
    "generate_impression",
  ];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectStartCommand = (text: string): boolean => {
  const navigationPhrases = ["start"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectStopCommand = (text: string): boolean => {
  const navigationPhrases = ["stop"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectPauseCommand = (text: string): boolean => {
  const navigationPhrases = ["pause", "hold"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectResumeCommand = (text: string): boolean => {
  const navigationPhrases = ["resume"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectRefreshCommand = (text: string): boolean => {
  const navigationPhrases = ["refresh"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};

export const detectimportGuidelineCommand = (text: string): boolean => {
  const navigationPhrases = ["import_guidelines", "insert_guidelines"];

  const lowerText = text.toLowerCase().trim();
  return navigationPhrases.includes(lowerText);
};
