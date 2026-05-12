import { useState, useRef, useEffect } from "react";
import {
  Mic,
  ChevronUp,
  Menu,
  CircleStop,
  Pause,
  Play,
  RotateCcw,
  Send,
  ChevronDown,
} from "lucide-react";
import { toast, Toaster } from "sonner";
import TemplateMenu from "./TemplateMenu";
import {
  triggerNextFieldEvent,
  triggerRefreshEvent,
  triggerStopEvent,
} from "../utils/events";
import type {
  FieldPrompt,
  MediaRecorderState,
  NextFieldResponse,
  Template,
} from "../types";
import { updateDictationMode } from "../services/api";
import { floatTo16BitPCM } from "../utils/audioUtils";
import {
  detectimportGuidelineCommand,
  detectNavigationCommand,
  detectRefreshCommand,
  detectStopCommand,
} from "../utils/commandDetection";
import {
  highlightCurrentField,
  normalizeReportTags,
  pareseInitialTemplateReport,
  parseReportWithTags,
} from "../utils/reportParsing";

const MedicalReportUI = () => {
  const BASE_URL = import.meta.env.VITE_API_BASE_URL;
  const WS_URL = import.meta.env.VITE_WS_URL;

  // UI State
  const [reportText, setReportText] = useState("");
  const [tempReportText, setTempReportText] = useState("");
  const [transcribedText, setTranscribedText] = useState("");
  const [isExpanded, setIsExpanded] = useState(false);
  const [isAgenticMode, setIsAgenticMode] = useState(true);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState("");
  const [isSignDropdownOpen, setIsSignDropdownOpen] = useState(false);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [hasParams, setHasParams] = useState(false);
  const [_sessionStatus, setSessionStatus] = useState<any>(null);
  const [isSignInDisabled, setIsSignInDisabled] = useState(true);

  // const processIdRef = useRef(0);

  // Recording & WebSocket State
  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingSession, setIsLoadingSession] = useState(false);
  const [_isWsConnected, setIsWsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorderState | null>(null);
  const audioAnalyserRef = useRef<AnalyserNode | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const reportDivRef = useRef<HTMLDivElement>(null);

  // Field-by-field state
  const [currentField, setCurrentField] = useState<FieldPrompt | null>(null);
  const currentFieldRef = useRef<FieldPrompt | null>(null);

  useEffect(() => {
    currentFieldRef.current = currentField;
  }, [currentField]);

  const [fieldsRemaining, setFieldsRemaining] = useState<number | null>(null);
  const [_isFieldByFieldComplete, setIsFieldByFieldComplete] = useState(false);
  const [isProgressing, setIsProgressing] = useState(false);
  const [_isFirstTime, setIsFirstTime] = useState(true);
  const [
    _isGenerateImpressionButtonClicked,
    setisGenerateImpressionButtonClicked,
  ] = useState(false);
  const isGenerateImpressionClickedRef = useRef(false);

  useEffect(() => {
    isGenerateImpressionClickedRef.current = _isGenerateImpressionButtonClicked;
  }, [_isGenerateImpressionButtonClicked]);

  const [isImportGuidelineDetected, setIsImportGuidelineDetected] =
    useState(false);

  const [isReportFocused, setIsReportFocused] = useState(false);

  // Transcript handling
  interface TranscriptItem {
    text: string;
    confidence: number | null;
    timestamp: string;
    commitId?: string;
  }

  const [transcripts, setTranscripts] = useState<TranscriptItem[]>([]);
  const [_fullTranscript, setFullTranscript] = useState("");

  const [lastAutoUpdatedTranscript, setLastAutoUpdatedTranscript] =
    useState("");
  const [hasManualEdit, setHasManualEdit] = useState(false);
  const [isProcessingManualEdit, setIsProcessingManualEdit] = useState(false);

  const processTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastProcessTimeRef = useRef<number>(0);

  const transcriptTextareaRef = useRef<HTMLTextAreaElement>(null);

  const [templateStructure, setTemplateStructure] = useState<string>("");

  useEffect(() => {
    if (_isFieldByFieldComplete) {
      setIsSignInDisabled(false);
      return;
    }

    if (isLoadingSession || isRecording) {
      setIsSignInDisabled(true);
    } else {
      setIsSignInDisabled(false);
    }
  }, [isLoadingSession, isRecording]);

  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const existingSessionId = urlParams.get("session_id");

    if (!existingSessionId) {
      setHasParams(false);
      setIsLoadingSession(false);
      return;
    }

    // Immediately set loading state to prevent other effects from running
    setHasParams(true);
    setIsLoadingSession(true);

    const loadExistingSession = async () => {
      console.log(`📋 Found existing session_id in URL: ${existingSessionId}`);
      setSessionId(existingSessionId);

      try {
        // Step 1: Fetch session status first
        const statusResponse = await fetch(
          `${BASE_URL}/api/v1/session/${existingSessionId}/status`
        );

        if (!statusResponse.ok) {
          throw new Error("Failed to fetch session status");
        }

        const statusData = await statusResponse.json();
        setSessionStatus(statusData);
        console.log("✅ Session status loaded:", statusData);

        // Step 2: Set dictation mode from session status
        if (statusData.dictation_mode) {
          const isAgentic = statusData.dictation_mode === "generative";
          setIsAgenticMode(isAgentic);
          console.log(`📋 Dictation mode set to: ${statusData.dictation_mode}`);
        }

        // Step 3: Fetch templates list if not already loaded
        if (templates.length === 0) {
          const templatesResponse = await fetch(`${BASE_URL}/api/v1/templates`);
          const templatesData = await templatesResponse.json();
          setTemplates(templatesData.templates || []);
        }

        // Step 4: Set exam type (template) from session status FIRST
        let loadedTemplateStructure = "";
        if (statusData.exam_type) {
          console.log(
            `📋 Setting exam type from session: ${statusData.exam_type}`
          );
          setSelectedTemplate(statusData.exam_type);

          // Fetch template structure
          const templateResponse = await fetch(
            `${BASE_URL}/api/v1/templates/${statusData.exam_type}`
          );
          if (templateResponse.ok) {
            const templateData = await templateResponse.json();
            if (templateData.structure) {
              loadedTemplateStructure = templateData.structure;
              setTemplateStructure(
                pareseInitialTemplateReport(
                  templateData.structure,
                  isAgenticMode
                )
              );
              console.log(
                "✅ Template structure loaded for exam type:",
                statusData.exam_type
              );

              setReportText(
                pareseInitialTemplateReport(
                  templateData.structure,
                  isAgenticMode
                )
              );
            }
          }
        }

        // Step 5: Load transcript
        const transcriptResponse = await fetch(
          `${BASE_URL}/api/v1/transcription/${existingSessionId}`
        );

        if (transcriptResponse.ok) {
          const transcriptData = await transcriptResponse.json();
          const transcriptText = transcriptData.transcript_text || "";
          setTranscribedText(transcriptText);
          setFullTranscript(transcriptText);
          setLastAutoUpdatedTranscript(transcriptText);

          if (transcriptText) {
            const items: TranscriptItem[] = [
              {
                text: transcriptText,
                confidence: null,
                timestamp: new Date().toLocaleTimeString("en-US", {
                  hour: "2-digit",
                  minute: "2-digit",
                  second: "2-digit",
                  hour12: true,
                }),
              },
            ];
            setTranscripts(items);
          }

          console.log(
            "✅ Loaded transcript:",
            transcriptText.substring(0, 100)
          );
        }

        // Step 6: Load report - use existing or fallback to template structure
        const reportResponse = await fetch(
          `${BASE_URL}/api/v1/report/${existingSessionId}`
        );

        if (reportResponse.ok) {
          const reportData = await reportResponse.json();
          const reportText = reportData.report_text || "";

          if (reportText && reportText.trim()) {
            // Report exists - use it
            setReportText(
              pareseInitialTemplateReport(reportText, isAgenticMode)
            );
            // setReportText(reportText);
            console.log(
              "✅ Loaded existing report:",
              reportText.substring(0, 100)
            );
          } else {
            // Report is empty - use template structure
            setReportText(
              pareseInitialTemplateReport(
                loadedTemplateStructure,
                isAgenticMode
              )
            );
            // setReportText(loadedTemplateStructure);
            console.log("📋 Report is empty, using template structure");
          }
        } else if (reportResponse.status === 404) {
          // Report not found - use template structure
          setReportText(
            pareseInitialTemplateReport(loadedTemplateStructure, isAgenticMode)
          );
          // setReportText(loadedTemplateStructure);
          console.log("📋 Report not found (404), using template structure");
        } else {
          // Other error - still try to use template structure
          setReportText(
            pareseInitialTemplateReport(loadedTemplateStructure, isAgenticMode)
          );
          // setReportText(loadedTemplateStructure);
          console.log("⚠️ Report API error, using template structure");
        }

        setIsLoadingSession(false);
        // toast.success("Session loaded successfully!");
      } catch (error) {
        console.error("❌ Failed to load existing session:", error);
        // toast.error("Failed to load session data");
        setHasParams(false);
        setIsLoadingSession(false);
      }
    };

    loadExistingSession();
  }, [BASE_URL]);

  useEffect(() => {
    if (!sessionId || !hasParams || isLoadingSession) return;

    const timeoutId = setTimeout(async () => {
      await saveSessionData(sessionId);
    }, 2000);

    return () => clearTimeout(timeoutId);
  }, [transcribedText, reportText, sessionId, hasParams, isLoadingSession]);

  useEffect(() => {
    const handleBeforeUnload = () => {
      if (sessionId && (transcribedText || reportText)) {
        const transcriptBlob = new Blob(
          [JSON.stringify({ transcript_text: transcribedText })],
          { type: "application/json" }
        );
        const reportBlob = new Blob(
          [JSON.stringify({ transcript_text: reportText })],
          { type: "application/json" }
        );

        navigator.sendBeacon(
          `${BASE_URL}/api/v1/transcription/${sessionId}`,
          transcriptBlob
        );
        navigator.sendBeacon(
          `${BASE_URL}/api/v1/report/${sessionId}`,
          reportBlob
        );
      }
    };

    window.addEventListener("beforeunload", handleBeforeUnload);

    return () => {
      window.removeEventListener("beforeunload", handleBeforeUnload);
    };
  }, [sessionId, transcribedText, reportText, BASE_URL]);

  useEffect(() => {
    const fetchTemplates = async () => {
      if (isLoadingSession) return;

      try {
        const response = await fetch(`${BASE_URL}/api/v1/templates`);
        const data = await response.json();
        const templatesData = data.templates || [];
        setTemplates(templatesData);

        if (templatesData.length > 0 && !hasParams) {
          const firstTemplateId = templatesData[0].id;
          setSelectedTemplate(firstTemplateId);

          const templateResponse = await fetch(
            `${BASE_URL}/api/v1/templates/${firstTemplateId}`
          );
          if (templateResponse.ok) {
            const templateData = await templateResponse.json();
            if (templateData.structure) {
              setTemplateStructure(
                pareseInitialTemplateReport(
                  templateData.structure,
                  isAgenticMode
                )
              );
              setReportText(
                pareseInitialTemplateReport(
                  templateData.structure,
                  isAgenticMode
                )
              );
            }
          }
        }
      } catch (error) {
        console.error("Failed to fetch templates:", error);
      }
    };

    if (!isLoadingSession) {
      fetchTemplates();
    }
  }, [BASE_URL, isLoadingSession]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      if (!target.closest(".relative")) {
        setIsSignDropdownOpen(false);
      }
    };

    if (isSignDropdownOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }

    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [isSignDropdownOpen]);

  useEffect(() => {
    return () => {
      if (processTimeoutRef.current) {
        clearTimeout(processTimeoutRef.current);
      }
    };
  }, []);

  useEffect(() => {
    if (transcripts.length > 0) {
      const combined = transcripts.map((t) => t.text).join(" ");
      setFullTranscript(combined);
      setTranscribedText(combined);
      setLastAutoUpdatedTranscript(combined);
      setHasManualEdit(false);

      if (!isLoadingSession && (isRecording || !hasParams)) {
        debouncedGenerateReport(combined);
      }

      setTimeout(() => {
        if (!hasManualEdit && transcriptTextareaRef.current) {
          transcriptTextareaRef.current.scrollTop =
            transcriptTextareaRef.current.scrollHeight;
        }
      }, 0);
    }
  }, [transcripts, isLoadingSession, hasParams, isRecording]);

  useEffect(() => {
    if (reportDivRef.current && !isReportFocused) {
      reportDivRef.current.innerHTML = parseReportWithTags(reportText);
    }
  }, [reportText, isReportFocused]);

  const initializeSession = async (): Promise<string | null> => {
    try {
      setIsFirstTime(true);
      const payload = {
        patient_metadata: {
          patient_name: "",
          mrn: "",
          age: null,
          sex: "",
          exam_description: "",
          accession_number: "",
          reason_for_exam: "",
          clinical_information: "",
          template_type: "",
        },
        dictation_mode: isAgenticMode ? "generative" : "field_by_field",
        template_type: selectedTemplate,
      };

      const response = await fetch(`${BASE_URL}/api/v1/session/initialize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      return data.session_id;
    } catch (error) {
      console.error("Failed to initialize session:", error);
      return null;
    }
  };

  const handleTemplateChange = async (
    e: React.ChangeEvent<HTMLSelectElement>
  ) => {
    const newTemplateId = e.target.value;
    setSelectedTemplate(newTemplateId);

    if (!isRecording) {
      try {
        const response = await fetch(
          `${BASE_URL}/api/v1/templates/${newTemplateId}`
        );
        if (response.ok) {
          const templateData = await response.json();

          if (templateData.structure) {
            setTemplateStructure(
              pareseInitialTemplateReport(templateData.structure, isAgenticMode)
            );
            setReportText(
              pareseInitialTemplateReport(templateData.structure, isAgenticMode)
            );
            console.log(
              "✅ Template structure loaded:",
              templateData.structure
            );
          }
        } else {
          console.error("Failed to fetch template details");
        }
      } catch (error) {
        console.error("Error fetching template details:", error);
      }
    }
  };

  const handleGenerateReport = async (transcript: string): Promise<void> => {
    if (!transcript || transcript.trim().length < 5) return;
    // const currentId = ++processIdRef.current;

    try {
      setIsProcessingManualEdit(true);
      console.log("🤖 Calling process API with transcript...");

      const response = await fetch(`${BASE_URL}/api/v1/process`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transcript_text: transcript,
          template_type: selectedTemplate,
          session_id: sessionId,
        }),
      });

      if (response.ok) {
        const data = await response.json();

        // if (currentId !== processIdRef.current) {
        //   return;
        // }
        const report = data.report_text;
        console.log("✅ Report generated:", report);
        setTempReportText(report);

        if (!isRecording && !hasManualEdit) {
          return;
        }

        if (
          isAgenticMode &&
          isImportGuidelineDetected &&
          selectedTemplate == "MR_HEAD"
        ) {
          if (report.length !== 0)
            setReportText(
              report +
                "\n\n<ai>Recommendations:</ai> \n<ai>Recommend management per ACR incidental pituitary lesion guidelines. For an asymptomatic pituitary microincidentaloma of this size, suggested management includes baseline endocrine evaluation and visual field testing if clinically indicated, with follow-up pituitary-protocol MRI in approximately 1 year to assess stability, then less frequent imaging if unchanged.</ai>"
            );
          else
            setReportText(
              templateStructure +
                "\n<ai>Recommendations:</ai> \n<ai>Recommend management per ACR incidental pituitary lesion guidelines. For an asymptomatic pituitary microincidentaloma of this size, suggested management includes baseline endocrine evaluation and visual field testing if clinically indicated, with follow-up pituitary-protocol MRI in approximately 1 year to assess stability, then less frequent imaging if unchanged.</ai>"
            );
        } else if (!isAgenticMode) {
          const liveIsGenerateImpression =
            isGenerateImpressionClickedRef.current;

          if (!liveIsGenerateImpression) {
            let processedValue = report;

            processedValue = processedValue.replace(
              /<f>Impression:<\/f>[\s\S]*/,
              ""
            );

            processedValue = processedValue.replace("\n## Impression:\n", "");

            processedValue = processedValue.replace(
              /## Impression:[\s\S]*/,
              ""
            );
            processedValue = processedValue.replace(/Impression:[\s\S]*/, "");
            processedValue = processedValue.replace("\n## Impression:\n", "");
            if (processedValue.length > 0) {
              const liveCurrentField =
                currentFieldRef.current?.field_name || null;

              setReportText(
                highlightCurrentField(processedValue, liveCurrentField)
              );
            }
          } else {
            if (report.length > 0) {
              const liveCurrentField =
                currentFieldRef.current?.field_name || null;

              setReportText(highlightCurrentField(report, liveCurrentField));
            }
          }
        } else if (report.length > 0) setReportText(report);
      }
    } catch (error) {
      console.error("Failed to generate report:", error);
    } finally {
      setIsProcessingManualEdit(false);
    }
  };

  const debouncedGenerateReport = (transcript: string): void => {
    if (!transcript || transcript.trim().length < 5) return;

    const now = Date.now();
    const timeSinceLastProcess = now - lastProcessTimeRef.current;

    if (processTimeoutRef.current) {
      clearTimeout(processTimeoutRef.current);
    }

    if (timeSinceLastProcess < 5000) {
      const remainingTime = 5000 - timeSinceLastProcess;
      console.log(`⏳ Process API will be called in ${remainingTime}ms`);
      processTimeoutRef.current = setTimeout(() => {
        lastProcessTimeRef.current = Date.now();
        handleGenerateReport(transcript);
      }, remainingTime);
    } else {
      console.log("🤖 5 seconds passed, calling process API now");
      lastProcessTimeRef.current = Date.now();
      handleGenerateReport(transcript);
    }
  };

  const handleTranscriptChange = (
    e: React.ChangeEvent<HTMLTextAreaElement>
  ) => {
    const newValue = e.target.value;
    setTranscribedText(newValue);

    if (newValue !== lastAutoUpdatedTranscript) {
      setHasManualEdit(true);
    } else {
      setHasManualEdit(false);
    }
  };

  const handleManualEditProcess = async (): Promise<void> => {
    await handleGenerateReport(transcribedText);
    setLastAutoUpdatedTranscript(transcribedText);
    setHasManualEdit(false);
  };

  const startRecording = async (sid: string): Promise<void> => {
    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log("✅ WebSocket connected");
        setIsWsConnected(true);
        setIsRecording(true);
        setIsPaused(false);
        setIsLoading(false);
        ws.send(
          JSON.stringify({
            type: "metadata",
            session_id: sid,
            patient_metadata: {},
            dictation_mode: isAgenticMode ? "generative" : "field_by_field",
            template_type: selectedTemplate,
          })
        );
        setupAudioStreaming(ws);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "transcript_update" && data.transcript) {
            const transcriptText = data.transcript.text;
            const isPartial = data.transcript.is_partial ?? true;
            const confidence = data.transcript.confidence;
            const commitId = data.transcript.commit_id;

            if (!isPartial) {
              console.log("Not partial", data);
            }

            if (!isAgenticMode && !isPartial && transcriptText) {
              if (detectNavigationCommand(transcriptText)) {
                triggerNextFieldEvent();
              }
            }

            if (!isPartial && detectStopCommand(transcriptText)) {
              triggerStopEvent();
            }

            if (!isPartial && detectRefreshCommand(transcriptText)) {
              triggerRefreshEvent();
            }

            if (!isPartial && detectimportGuidelineCommand(transcriptText)) {
              setIsImportGuidelineDetected(true);
            }

            if (!isPartial) {
              const newItem: TranscriptItem = {
                text: transcriptText,
                confidence,
                timestamp: new Date().toLocaleTimeString("en-US", {
                  hour: "2-digit",
                  minute: "2-digit",
                  second: "2-digit",
                  hour12: true,
                }),
                commitId,
              };

              setTranscripts((prev) => [...prev, newItem]);
            }
          }

          if (data.type === "report_update" && data.report_update) {
            const reportUpdate = data.report_update;
            if (reportUpdate.fields) {
              const formattedReport = Object.entries(reportUpdate.fields)
                .map(([key, value]) => {
                  const fieldName = key.replace(/_/g, " ").toUpperCase();
                  return `${fieldName}:\n${value}`;
                })
                .join("\n\n");
              console.log("📄 Report update from WebSocket:", formattedReport);
              setReportText(formattedReport);
            }
          }

          if (data.type === "final_report_update" && data.report_fields) {
            const formattedReport = Object.entries(data.report_fields)
              .map(([key, value]) => {
                const fieldName = key.replace(/_/g, " ").toUpperCase();
                return `${fieldName}:\n${value}`;
              })
              .join("\n\n");
            console.log("📄 Final report update:", formattedReport);
            setReportText(formattedReport);
          }
        } catch (error) {
          console.error("Error parsing WebSocket message:", error);
        }
      };

      ws.onerror = (err) => {
        console.error("WebSocket error:", err);
        setIsWsConnected(false);
        stopAudioStreaming();
        setIsRecording(false);
        setIsLoading(false);
      };

      ws.onclose = () => {
        console.log("🔌 WebSocket closed");
        setIsWsConnected(false);
        stopAudioStreaming();
      };
    } catch (error) {
      console.error("Failed to start recording:", error);
      setIsWsConnected(false);
      setIsRecording(false);
      setIsLoading(false);
    }
  };

  const setupAudioStreaming = async (ws: WebSocket): Promise<void> => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const audioCtx = new AudioContext({ sampleRate: 16000 });
      const source = audioCtx.createMediaStreamSource(stream);
      const processor = audioCtx.createScriptProcessor(4096, 1, 1);

      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyser.smoothingTimeConstant = 0.8;
      source.connect(analyser);
      audioAnalyserRef.current = analyser;

      source.connect(processor);
      processor.connect(audioCtx.destination);

      const pauseState = { isPaused: false };
      let keepaliveInterval: number | null = null;

      startCanvasVisualization();

      processor.onaudioprocess = (e) => {
        if (ws.readyState !== WebSocket.OPEN) return;

        if (!pauseState.isPaused) {
          const input = e.inputBuffer.getChannelData(0);
          const pcmBuffer = floatTo16BitPCM(input);
          try {
            ws.send(pcmBuffer);
          } catch (err) {
            console.error("Error sending audio:", err);
          }
        }
      };

      const startKeepaliveLoop = () => {
        if (keepaliveInterval) return;
        const silentFrame = new Int16Array(1600).buffer;
        keepaliveInterval = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(silentFrame);
          }
        }, 3000);
        console.log("💓 Silent keepalive loop started");
      };

      const stopKeepaliveLoop = () => {
        if (keepaliveInterval) {
          clearInterval(keepaliveInterval);
          keepaliveInterval = null;
          console.log("🛑 Silent keepalive loop stopped");
        }
      };

      mediaRecorderRef.current = {
        stop: () => {
          processor.disconnect();
          source.disconnect();
          analyser.disconnect();
          audioCtx.close();
          stream.getTracks().forEach((t) => t.stop());
          stopCanvasVisualization();
          stopKeepaliveLoop();
        },
        pause: () => {
          pauseState.isPaused = true;
          startKeepaliveLoop();
          stopCanvasVisualization();
        },
        resume: () => {
          pauseState.isPaused = false;
          stopKeepaliveLoop();
          startCanvasVisualization();
        },
        stream,
      };

      console.log("🎤 Audio streaming started (Streamlit-style keepalive)");
    } catch (err) {
      console.error("Failed to access microphone:", err);
      toast.error("Failed to access microphone");
    }
  };

  const startCanvasVisualization = () => {
    if (!audioAnalyserRef.current || !canvasRef.current) return;

    const analyser = audioAnalyserRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);

    const draw = () => {
      animationFrameRef.current = requestAnimationFrame(draw);

      analyser.getByteFrequencyData(dataArray);

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const barCount = 40;
      const barWidth = canvas.width / barCount;
      const step = Math.floor(bufferLength / barCount);

      for (let i = 0; i < barCount; i++) {
        const index = i * step;
        const value = dataArray[index];
        const percent = value / 255;
        const barHeight = Math.max(4, percent * canvas.height);
        const x = i * barWidth;
        const y = (canvas.height - barHeight) / 2;

        const gradient = ctx.createLinearGradient(0, y, 0, y + barHeight);
        gradient.addColorStop(0, `rgba(59, 130, 246, ${0.5 + percent * 0.5})`);
        gradient.addColorStop(1, `rgba(96, 165, 250, ${0.5 + percent * 0.5})`);

        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.roundRect(x + 1, y, barWidth - 2, barHeight, 2);
        ctx.fill();
      }
    };

    draw();
  };

  const stopCanvasVisualization = () => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    if (canvasRef.current) {
      const ctx = canvasRef.current.getContext("2d");
      if (ctx) {
        ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
      }
    }
  };

  const stopAudioStreaming = (): void => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current = null;
    }
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsWsConnected(false);
    stopCanvasVisualization();
  };

  const callPauseAPI = async (sid: string): Promise<void> => {
    try {
      console.log("⏸️ Calling pause API...");
      await fetch(`${BASE_URL}/api/v1/session/${sid}/pause`, {
        method: "POST",
      });
      console.log("✅ Pause API called successfully");
    } catch (error) {
      console.error("Failed to call pause API:", error);
    }
  };

  const callResumeAPI = async (sid: string): Promise<void> => {
    try {
      console.log("▶️ Calling resume API...");
      await fetch(`${BASE_URL}/api/v1/session/${sid}/resume`, {
        method: "POST",
      });
      console.log("✅ Resume API called successfully");
    } catch (error) {
      console.error("Failed to call resume API:", error);
    }
  };

  const handleMicClick = async (): Promise<void> => {
    if (!isRecording) {
      setIsFirstTime(false);
      setIsImportGuidelineDetected(false);
      setisGenerateImpressionButtonClicked(false);
      setIsLoading(true);
      setReportText(templateStructure);

      if (hasParams && sessionId) {
        console.log(`📄 Resuming existing session: ${sessionId}`);

        try {
          const mode = isAgenticMode ? "generative" : "field_by_field";
          await updateDictationMode(sessionId, mode);

          if (!isAgenticMode) {
            console.log("📋 Field-by-field mode - fetching first field...");
            await fetchFieldPrompt(sessionId);
          }

          await callResumeAPI(sessionId);

          await startRecording(sessionId);

          return;
        } catch (error) {
          console.error("Failed to resume session:", error);
          setIsLoading(false);
          return;
        }
      }

      console.log(
        `🎯 Starting session in ${
          isAgenticMode ? "Agentic" : "Field by Field"
        } mode`
      );
      const sid = await initializeSession();

      if (sid) {
        setSessionId(sid);
        setIsFieldByFieldComplete(false);
        setTranscripts([]);
        setFullTranscript("");
        setTranscribedText("");

        setHasManualEdit(false);
        setLastAutoUpdatedTranscript("");
        lastProcessTimeRef.current = 0;

        if (!isAgenticMode) {
          console.log("📋 Field-by-field mode - fetching first field...");
          await fetchFieldPrompt(sid);
        }

        await startRecording(sid);
      } else {
        setIsLoading(false);
      }
    } else {
      setIsRecording(false);
      setIsPaused(false);

      if (processTimeoutRef.current) {
        clearTimeout(processTimeoutRef.current);
        processTimeoutRef.current = null;
      }

      stopAudioStreaming();
      if (wsRef.current) {
        wsRef.current.close();
      }

      if (sessionId) {
        await saveSessionData(sessionId);
      }
      stopAudioStreaming();
      await handleStop();
      if (wsRef.current) wsRef.current.close();
    }
  };

  const handlePause = async (): Promise<void> => {
    if (sessionId) {
      await callPauseAPI(sessionId);
    }
    if (mediaRecorderRef.current?.pause) {
      mediaRecorderRef.current.pause();
    }
    setIsPaused(true);
  };

  const handleResume = async (): Promise<void> => {
    if (sessionId) {
      await callResumeAPI(sessionId);
    }
    if (mediaRecorderRef.current?.resume) {
      mediaRecorderRef.current.resume();
    }
    setIsPaused(false);
  };

  const handleStop = async (): Promise<void> => {
    setIsSignInDisabled(false);
    if (sessionId) {
      await saveSessionData(sessionId);
    }
    if (isRecording) {
      stopAudioStreaming();
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    }

    if (sessionId) {
      try {
        await fetch(`${BASE_URL}/api/v1/session/${sessionId}/reset`, {
          method: "POST",
        });
      } catch (error) {
        console.error("Failed to reset session:", error);
      }
    }

    setIsFirstTime(true);

    setIsFieldByFieldComplete(false);
    setCurrentField(null);
    setFieldsRemaining(null);
    setIsRecording(false);
    setHasManualEdit(false);
    setLastAutoUpdatedTranscript("");
    lastProcessTimeRef.current = 0;

    setisGenerateImpressionButtonClicked(false);
    setIsImportGuidelineDetected(false);

    if (processTimeoutRef.current) {
      clearTimeout(processTimeoutRef.current);
    }
  };

  const handleRefresh = async (): Promise<void> => {
    if (sessionId) {
      await saveSessionData(sessionId);
    }
    if (isRecording) {
      stopAudioStreaming();
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    }

    if (sessionId) {
      try {
        await fetch(`${BASE_URL}/api/v1/session/${sessionId}/reset`, {
          method: "POST",
        });
      } catch (error) {
        console.error("Failed to reset session:", error);
      }
    }

    setIsFirstTime(true);
    setTranscripts([]);
    setFullTranscript("");
    setTranscribedText("");

    setReportText(templateStructure);

    setIsFieldByFieldComplete(false);
    setCurrentField(null);
    setFieldsRemaining(null);
    setIsRecording(false);
    setHasManualEdit(false);
    setLastAutoUpdatedTranscript("");
    lastProcessTimeRef.current = 0;

    setisGenerateImpressionButtonClicked(false);
    setIsImportGuidelineDetected(false);

    if (processTimeoutRef.current) {
      clearTimeout(processTimeoutRef.current);
    }
  };

  const fetchFieldPrompt = async (sid: string): Promise<void> => {
    try {
      const response = await fetch(
        `${BASE_URL}/api/v1/session/${sid}/field-prompt`
      );

      if (response.ok) {
        const fieldData: FieldPrompt = await response.json();
        setCurrentField(fieldData);
        console.log("📋 Initial field loaded:", fieldData.field_name);

        setReportText((prevReport) =>
          highlightCurrentField(prevReport, fieldData.field_name)
        );

        console.log("🔧 Making dummy next-field call to initialize backend...");
        try {
          const dummyResponse = await fetch(
            `${BASE_URL}/api/v1/session/${sid}/next-field`,
            { method: "POST" }
          );

          if (dummyResponse.ok) {
            const dummyData = await dummyResponse.json();
            console.log("🔧 Dummy next-field result (ignored):", dummyData);
          }
        } catch (error) {
          console.error("Dummy next-field call failed (non-critical):", error);
        }
      }
    } catch (error) {
      console.error("Error fetching field prompt:", error);
    }
  };

  const handleNextField = async (): Promise<void> => {
    if (currentField?.field_name === "Impression") {
      setIsProgressing(true);
      setisGenerateImpressionButtonClicked(true);

      await new Promise((resolve) => setTimeout(resolve, 5000));

      await handleGenerateReport(transcribedText);
      setIsProgressing(false);
      setReportText(tempReportText);
    }

    if (!sessionId || !currentField) {
      console.error("No active session or field");
      return;
    }

    try {
      await saveSessionData(sessionId);
      setIsProgressing(true);
      console.log("➡️ Moving to next field...");

      console.log("🔧 Calling field-prompt to activate session...");
      const activateResponse = await fetch(
        `${BASE_URL}/api/v1/session/${sessionId}/field-prompt`
      );

      if (activateResponse.ok) {
        const activateData = await activateResponse.json();
        console.log(
          "🔧 Session activated with field:",
          activateData.field_name
        );
      }

      const response = await fetch(
        `${BASE_URL}/api/v1/session/${sessionId}/next-field`,
        { method: "POST" }
      );

      if (!response.ok) {
        throw new Error(`Next field API failed: ${response.status}`);
      }

      const nextFieldResponse: NextFieldResponse = await response.json();
      console.log("✅ Next field response:", nextFieldResponse);
      setFieldsRemaining(nextFieldResponse.fields_remaining);

      if (
        nextFieldResponse.current_field === null &&
        nextFieldResponse.fields_remaining === 0
      ) {
        setReportText(normalizeReportTags(tempReportText));
        setReportText(tempReportText);

        console.log("🎉 All fields completed!");
        setIsFieldByFieldComplete(true);
        setCurrentField(null);
        setIsRecording(false);
        stopAudioStreaming();
        setIsSignInDisabled(false);

        setReportText(tempReportText);

        return;
      }

      const fieldPromptResponse = await fetch(
        `${BASE_URL}/api/v1/session/${sessionId}/field-prompt`
      );

      if (fieldPromptResponse.ok) {
        const newFieldData: FieldPrompt = await fieldPromptResponse.json();
        console.log("📋 New field loaded:", newFieldData.field_name);
        setCurrentField(newFieldData);
        let report = reportText;

        setReportText(highlightCurrentField(report, newFieldData.field_name));
      } else {
        throw new Error("Failed to fetch new field prompt");
      }

      if (currentField?.field_name === "Impression") {
        await handleGenerateReport(transcribedText);
      }

      // let report = reportText;
      // const liveCurrentField = currentFieldRef.current?.field_name || null;

      // setReportText(highlightCurrentField(report, liveCurrentField));
    } catch (error) {
      console.error("Error progressing to next field:", error);
    } finally {
      setIsProgressing(false);
    }
  };

  useEffect(() => {
    const handleNextFieldEvent = () => {
      handleNextField();
    };

    document.addEventListener(
      "nextFieldCommand",
      handleNextFieldEvent as EventListener
    );

    return () => {
      document.removeEventListener(
        "nextFieldCommand",
        handleNextFieldEvent as EventListener
      );
    };
  }, [handleNextField, sessionId, currentField]);

  useEffect(() => {
    const handleStartEvent = () => {
      if (!isRecording) handleMicClick();
    };

    document.addEventListener(
      "startCommand",
      handleStartEvent as EventListener
    );

    return () => {
      document.removeEventListener(
        "startCommand",
        handleStartEvent as EventListener
      );
    };
  }, [handleMicClick, sessionId, currentField]);

  useEffect(() => {
    const handleStopEvent = () => {
      if (isRecording) handleMicClick();
    };

    document.addEventListener("stopCommand", handleStopEvent as EventListener);

    return () => {
      document.removeEventListener(
        "stopCommand",
        handleStopEvent as EventListener
      );
    };
  }, [handleMicClick, sessionId, currentField]);

  useEffect(() => {
    const handlePauseEvent = () => {
      handlePause();
    };

    document.addEventListener(
      "pauseCommand",
      handlePauseEvent as EventListener
    );

    return () => {
      document.removeEventListener(
        "pauseCommand",
        handlePauseEvent as EventListener
      );
    };
  }, [handlePause, sessionId, currentField]);

  useEffect(() => {
    const handleResumeEvent = () => {
      handleResume();
    };

    document.addEventListener(
      "resumeCommand",
      handleResumeEvent as EventListener
    );

    return () => {
      document.removeEventListener(
        "resumeCommand",
        handleResumeEvent as EventListener
      );
    };
  }, [handleResume, sessionId, currentField]);

  useEffect(() => {
    const handleRefreshEvent = () => {
      handleRefresh();
    };

    document.addEventListener(
      "refreshCommand",
      handleRefreshEvent as EventListener
    );

    return () => {
      document.removeEventListener(
        "refreshCommand",
        handleRefreshEvent as EventListener
      );
    };
  }, [handleRefresh, sessionId, currentField]);

  const handleModeToggle = async (): Promise<void> => {
    if (isRecording) return;
    const newMode = !isAgenticMode;

    setIsAgenticMode(!isAgenticMode);
    console.log(
      `📋 Mode switched to: ${!isAgenticMode ? "Field by Field" : "Agentic"}`
    );

    if (selectedTemplate) {
      try {
        const response = await fetch(
          `${BASE_URL}/api/v1/templates/${selectedTemplate}`
        );
        if (response.ok) {
          const templateData = await response.json();
          if (templateData.structure) {
            setTemplateStructure(
              pareseInitialTemplateReport(templateData.structure, newMode)
            );
            setReportText(
              pareseInitialTemplateReport(templateData.structure, newMode)
            );
            console.log("✅ Template reloaded after mode toggle");
          }
        }
      } catch (error) {
        console.error("Error reloading template after mode toggle:", error);
      }
    }
  };

  const saveSessionData = async (sid: string): Promise<void> => {
    if (!sid) return;

    try {
      console.log("💾 Saving session data...");

      await fetch(`${BASE_URL}/api/v1/transcription/${sid}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript_text: transcribedText }),
      });

      await fetch(`${BASE_URL}/api/v1/report/${sid}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript_text: reportText }),
      });

      console.log("✅ Session data saved successfully");
    } catch (error) {
      console.error("❌ Failed to save session data:", error);
    }
  };

  return (
    <div className="h-screen bg-[#1C2025] text-[#DDDEDF] flex flex-col overflow-hidden">
      <Toaster position="top-right" richColors closeButton />

      {isLoadingSession && (
        <div className="fixed inset-0 bg-[#1c2025] bg-opacity-70 flex items-center justify-center z-50">
          <div className="bg-[#353f4f] rounded-lg p-8 flex flex-col items-center gap-4">
            <div className="animate-spin">
              <svg
                className="w-12 h-12 text-blue-500"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                ></circle>
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                ></path>
              </svg>
            </div>
            <p className="text-lg font-semibold">Loading session...</p>
            <p className="text-sm text-[#DDDEDF]">Please wait</p>
          </div>
        </div>
      )}

      <style>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: #1C2025;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: #3a4556;
          border-radius: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: #4a5566;
        }
        .custom-scrollbar {
          scrollbar-width: thin;
          scrollbar-color: #3a4556 #1C2025;
        }

        .transcript-scrollbar::-webkit-scrollbar {
          width: 6px;
        }
        .transcript-scrollbar::-webkit-scrollbar-track {
          background: #353f4f;
        }
        .transcript-scrollbar::-webkit-scrollbar-thumb {
          background: #4a5566;
          border-radius: 3px;
        }
        .transcript-scrollbar::-webkit-scrollbar-thumb:hover {
          background: #5a6576;
        }
        .transcript-scrollbar {
          scrollbar-width: thin;
          scrollbar-color: #4a5566 #353f4f;
        }
      `}</style>

      {/* Top bar with transcribed textarea */}
      <div className="flex bg-[#353f4f] px-2 sm:px-4 py-3 border-b border-gray-700 relative shrink-0">
        <textarea
          ref={transcriptTextareaRef}
          value={transcribedText}
          onChange={handleTranscriptChange}
          className="w-full bg-transparent text-xs sm:text-sm text-[#DDDEDF] resize-none focus:outline-none pr-18 sm:pr-20 transcript-scrollbar leading-relaxed "
          style={{
            minHeight: isExpanded ? "144px" : "24px",
            maxHeight: isExpanded ? "144px" : "24px",
            transition: "min-height 0.3s ease, max-height 0.3s ease",
            lineHeight: "24px",
          }}
          rows={isExpanded ? 6 : 1}
          placeholder="Transcript will appear here..."
        />
        <div className="absolute top-3 right-2 sm:right-4 flex items-center gap-2">
          {hasManualEdit && (
            <button
              onClick={handleManualEditProcess}
              disabled={isProcessingManualEdit}
              className="w-6 h-6 sm:w-8 sm:h-8 bg-[#8A85FF] hover:bg-[#7975f3] disabled:bg-[#9a97f5] rounded-full flex items-center justify-center shrink-0 transition-all"
              title="Process manual edits"
            >
              <Send
                className={`w-3 h-3 sm:w-4 sm:h-4 ${
                  isProcessingManualEdit ? "animate-spin" : ""
                }`}
              />
            </button>
          )}
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="w-6 h-6 sm:w-8 sm:h-8 bg-gray-600 hover:bg-gray-500 rounded-full flex items-center justify-center shrink-0"
          >
            <ChevronUp
              className={`w-3 h-3 sm:w-4 sm:h-4 transition-transform ${
                isExpanded ? "rotate-180" : ""
              }`}
            />
          </button>
        </div>
      </div>

      {/* Main content area */}
      <div className="flex-1 flex flex-col p-2 sm:p-4 min-h-0">
        {/* Control bar */}
        <div className="flex items-start justify-between mb-2 sm:mb-4 gap-2 sm:gap-4 shrink-0">
          {/* Left group */}
          <div className="flex items-center gap-1 sm:gap-3 flex-wrap flex-1 min-w-0">
            <button
              onClick={handleMicClick}
              disabled={isLoading}
              className={`w-8 h-8 sm:w-10 sm:h-10 rounded flex items-center justify-center shrink-0 transition-all ${
                isRecording
                  ? "bg-red-600 hover:bg-red-700 animate-pulse"
                  : isLoading
                  ? "bg-[#7975f3] opacity-70"
                  : "bg-[#8A85FF] hover:bg-[#7975f3]"
              }`}
              title={
                isLoading
                  ? "Processing..."
                  : isRecording
                  ? "Stop Recording"
                  : "Start Recording"
              }
            >
              {isLoading ? (
                <div className="animate-spin">
                  <Mic className="w-4 h-4 sm:w-5 sm:h-5" />
                </div>
              ) : isRecording ? (
                <CircleStop className="w-4 h-4 sm:w-5 sm:h-5" />
              ) : (
                <Mic className="w-4 h-4 sm:w-5 sm:h-5" />
              )}
            </button>

            {isRecording && !isPaused && (
              <button
                onClick={handlePause}
                className="w-8 h-8 sm:w-10 sm:h-10 bg-[#8A85FF] hover:bg-[#7975f3] rounded flex items-center justify-center shrink-0 transition-all disabled:opacity-50"
                title="Pause Recording"
              >
                <Pause className="w-4 h-4 sm:w-5 sm:h-5" />
              </button>
            )}

            {isRecording && isPaused && (
              <button
                onClick={handleResume}
                className="w-8 h-8 sm:w-10 sm:h-10 bg-[#8A85FF] hover:bg-[#7975f3] rounded flex items-center justify-center shrink-0 transition-all disabled:opacity-50"
                title="Resume Recording"
              >
                <Play className="w-4 h-4 sm:w-5 sm:h-5" />
              </button>
            )}

            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="w-8 h-8 sm:w-10 sm:h-10 bg-[#353f4f] hover:bg-[#404959] rounded border border-gray-600 flex items-center justify-center shrink-0 transition-all disabled:opacity-50"
              title="Refresh Session"
            >
              <RotateCcw className="w-4 h-4 sm:w-5 sm:h-5" />
            </button>

            <select
              value={selectedTemplate}
              onChange={handleTemplateChange}
              disabled={isRecording || hasParams}
              className="bg-[#353f4f] text-[#DDDEDF] px-2 sm:px-4 py-1 sm:py-2 rounded border border-[#8A85FF] text-xs sm:text-sm min-w-[150px] sm:min-w-[250px] disabled:opacity-50 disabled:cursor-not-allowed transition-opacity focus:outline-none focus:ring-0"
              title={
                hasParams
                  ? "Cannot change template for existing session"
                  : isRecording
                  ? "Cannot change template while recording"
                  : "Select template"
              }
            >
              {templates.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>

            <div className="flex items-center gap-1 sm:gap-2 bg-[#353f4f] px-2 sm:px-3 py-1 sm:py-2 rounded border border-[#8A85FF] transition-all">
              <span
                className={`text-xs sm:text-sm transition-colors font-medium ${
                  isAgenticMode ? "text-[#dddeff]" : "text-gray-400"
                }`}
              >
                Generative
              </span>
              <button
                onClick={handleModeToggle}
                disabled={isRecording}
                className={`relative w-8 h-4 sm:w-10 sm:h-5 rounded-full transition-all ${
                  isRecording
                    ? "opacity-50 cursor-not-allowed"
                    : "cursor-pointer"
                } ${isAgenticMode ? "bg-[#8A85FF]" : "bg-[#8A85FF]"}`}
                title={
                  isRecording
                    ? "Cannot change mode while recording"
                    : `Switch to ${
                        isAgenticMode ? "Field by Field" : "Agentic"
                      } mode`
                }
              >
                <div
                  className={`absolute top-0.5 w-3 h-3 sm:w-4 sm:h-4 bg-[#DDDEDF] rounded-full transition-all duration-300 ${
                    isAgenticMode ? "left-0.5" : "right-0.5"
                  }`}
                ></div>
              </button>
              <span
                className={`text-xs sm:text-sm transition-colors font-medium ${
                  !isAgenticMode ? "text-[#dddeff]" : "text-gray-400"
                }`}
              >
                Field by Field
              </span>
            </div>

            <button
              onClick={() => setIsMenuOpen(true)}
              className="w-8 h-8 sm:w-10 sm:h-10 bg-[#353f4f] hover:bg-[#404959] rounded border border-gray-600 flex items-center justify-center shrink-0"
            >
              <Menu className="w-4 h-4 sm:w-5 sm:h-5" />
            </button>

            <canvas
              ref={canvasRef}
              width={400}
              height={40}
              className="rounded lg:block"
              style={{ background: "transparent" }}
            />

            <TemplateMenu
              isOpen={isMenuOpen}
              onClose={() => setIsMenuOpen(false)}
            />
          </div>

          {/* Right group */}
          <div className="relative shrink-0 inline-flex gap-1">
            <button
              disabled={isSignInDisabled}
              onClick={() => {
                console.log("Sign Final clicked - finalizing report");
                handleRefresh();
              }}
              className="px-3 sm:px-6 py-1 sm:py-2 text-xs sm:text-sm bg-[#8A85FF] hover:bg-[#7975f3] rounded flex items-center gap-1 sm:gap-2 disabled:opacity-50 transition-all"
              title="Sign report"
            >
              <span>Sign</span>
            </button>

            <button
              onClick={() => setIsSignDropdownOpen(!isSignDropdownOpen)}
              disabled={isSignInDisabled}
              className="px-2 py-1 sm:py-2 bg-[#8A85FF] hover:bg-[#7975f3] text-white rounded border-l border-[#7975f3] disabled:opacity-50 transition-colors"
            >
              <ChevronDown className="w-3 h-3 sm:w-4 sm:h-4" />
            </button>

            {isSignDropdownOpen && (
              <div className="absolute top-full mt-2 right-0 bg-gray-800 border border-gray-600 rounded shadow-lg overflow-hidden z-50 min-w-[120px]">
                <button
                  onClick={() => {
                    console.log("Sign Prelim clicked");
                    setIsSignDropdownOpen(false);
                    handleRefresh();
                  }}
                  className="w-full text-left px-3 sm:px-4 py-2 text-xs sm:text-sm text-[#DDDEDF] hover:bg-gray-700 transition-colors"
                >
                  Sign Prelim
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="flex-1 bg-[#1c2025] rounded-lg border border-gray-700 overflow-hidden flex flex-col min-h-0">
          <div className="bg-[#1c2025] px-2 sm:px-4 py-2 flex items-center justify-end gap-1 sm:gap-2 border-b border-gray-700 shrink-0">
            <button className="w-6 h-6 sm:w-8 sm:h-8 hover:bg-gray-700 rounded flex items-center justify-center text-xs sm:text-sm font-semibold">
              B
            </button>
            <button className="w-6 h-6 sm:w-8 sm:h-8 hover:bg-gray-700 rounded flex items-center justify-center text-xs sm:text-sm italic">
              I
            </button>
            <button className="w-6 h-6 sm:w-8 sm:h-8 hover:bg-gray-700 rounded flex items-center justify-center text-xs sm:text-sm underline">
              U
            </button>
          </div>

          <div className="flex-1 overflow-hidden flex flex-col min-h-0">
            <div
              ref={reportDivRef}
              contentEditable
              suppressContentEditableWarning
              onFocus={() => setIsReportFocused(true)}
              onBlur={(e) => {
                setIsReportFocused(false);
                const target = e.currentTarget;
                setTimeout(() => {
                  if (target && !isReportFocused) {
                    target.innerHTML = parseReportWithTags(reportText);
                  }
                }, 0);
              }}
              onInput={(e) => {
                const target = e.currentTarget;
                const html = target.innerHTML;

                let text = html
                  .replace(
                    /<span[^>]*style="[^"]*color:\s*#89c4f4[^"]*"[^>]*>(.*?)<\/span>/gi,
                    "<f>$1</f>"
                  )
                  .replace(
                    /<span[^>]*style="[^"]*color:\s*#8A85FF[^"]*"[^>]*>(.*?)<\/span>/gi,
                    "<ai>$1</ai>"
                  )
                  .replace(
                    /<span[^>]*style="[^"]*color:\s*#f6f6f6[^"]*"[^>]*>(.*?)<\/span>/gi,
                    "<user>$1</user>"
                  )
                  .replace(
                    /<span[^>]*style="[^"]*color:\s*#999999[^"]*"[^>]*>(.*?)<\/span>/gi,
                    "<g>$1</g>"
                  )
                  .replace(/<div>/g, "\n")
                  .replace(/<br\s*\/?>/g, "\n")
                  .replace(/<\/div>/g, "")
                  .replace(/&nbsp;/g, " ")
                  .replace(/<(?!\/?(?:f|ai|user|g)>)[^>]+>/gi, "");

                setReportText(text);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  document.execCommand("insertLineBreak");
                }
              }}
              className="flex-1 w-full bg-transparent text-[#DDDEDF] p-3 sm:p-6 focus:outline-none text-xs sm:text-sm leading-relaxed custom-scrollbar overflow-auto"
              style={{ whiteSpace: "pre-wrap", wordWrap: "break-word" }}
            />

            {!isAgenticMode && isRecording && currentField && (
              <div className="bg-[#252d3a] border-t border-gray-700 p-2 sm:p-3 shrink-0 relative">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <p className="text-xs sm:text-sm text-[#DDDEDF]">
                      <span className="font-semibold text-blue-400">
                        {currentField.field_name
                          ?.replace(/_/g, " ")
                          .toUpperCase()}
                      </span>
                      {/* <span className="ml-2">{currentField.prompt_text}</span> */}
                    </p>
                  </div>

                  <button
                    onClick={handleNextField}
                    disabled={isProgressing}
                    className={`shrink-0 px-3 py-1 rounded text-xs font-semibold transition-all whitespace-nowrap ${
                      !isProgressing
                        ? "bg-[#8A85FF] hover:bg-[#7975f3] text-[#DDDEDF]"
                        : "bg-gray-600 text-[#DDDEDF] opacity-50 cursor-not-allowed"
                    }`}
                    title="Proceed to next field"
                  >
                    {isProgressing
                      ? "..."
                      : currentField.field_name === "Impression"
                      ? "Generate Impression"
                      : "Next"}
                  </button>

                  {currentField.field_name !== "Impression" &&
                    fieldsRemaining !== null &&
                    fieldsRemaining !== undefined && (
                      <div className="absolute top-3 right-20 text-xs text-[#DDDEDF] bg-[#1C2025] px-3 py-1 rounded">
                        {fieldsRemaining}
                      </div>
                    )}

                  {currentField.field_name === "Impression" &&
                    fieldsRemaining !== null &&
                    fieldsRemaining !== undefined && (
                      <div className="absolute top-3 right-40 text-xs text-[#DDDEDF] bg-[#1C2025] px-3 py-1 rounded">
                        {fieldsRemaining}
                      </div>
                    )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default MedicalReportUI;
