export const triggerNextFieldEvent = () => {
  const event = new CustomEvent("nextFieldCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};

export const triggerStartEvent = () => {
  const event = new CustomEvent("startCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};

export const triggerStopEvent = () => {
  const event = new CustomEvent("stopCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};

export const triggerPauseEvent = () => {
  const event = new CustomEvent("pauseCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};

export const triggerResumeEvent = () => {
  const event = new CustomEvent("resumeCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};

export const triggerRefreshEvent = () => {
  const event = new CustomEvent("refreshCommand", {
    detail: { source: "voice" },
  });
  document.dispatchEvent(event);
};
