const BASE_URL = import.meta.env.VITE_API_BASE_URL;

export const updateDictationMode = async (sessionId: string, mode: string) => {
  try {
    const response = await fetch(
      `${BASE_URL}/api/v1/session/${sessionId}/mode?mode=${mode}`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error("Failed to update dictation mode");
    }

    return await response.json();
  } catch (error) {
    console.error("Error updating dictation mode:", error);
    throw error;
  }
};
