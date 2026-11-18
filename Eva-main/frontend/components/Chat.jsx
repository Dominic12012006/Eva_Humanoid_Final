"use client"

import React, { useState, useEffect, useRef } from "react"
import {
  Send,
  Mic,
  MessageSquare,
  LanguagesIcon,
  Type,
  MessageSquarePlus,
  ChevronDown,
} from "lucide-react"
import { ThinkingBubble, ListeningBubble, FullScreenStatus } from "./StatusBubble"

const Input = ({ placeholder, className, value, onChange, onKeyDown }) => (
  <input
    placeholder={placeholder}
    className={`p-3 border rounded-lg flex-1 bg-zinc-900 text-gray-100 placeholder-gray-500 focus:outline-none ${className}`}
    value={value}
    onChange={onChange}
    onKeyDown={onKeyDown}
  />
)

const Button = ({ onClick, children, variant, className, ariaLabel }) => (
  <button
    onClick={onClick}
    aria-label={ariaLabel}
    className={`p-3 rounded-lg transition-colors ${
      variant === "default"
        ? "bg-purple-600 hover:bg-purple-700 text-white"
        : "bg-zinc-800 hover:bg-zinc-700 text-white border border-zinc-700"
    } ${className || ""}`}
  >
    {children}
  </button>
)

const translations = {
  English: {
    placeholder: "Ask EVA something...",
    thinking: "EVA is thinking...",
    listening: "EVA is listening...",
    startMessage: `Say "EVA" or click the mic to start talking.`,
  },
  Hindi: {
    placeholder: "ईवीए से कुछ पूछें...",
    thinking: "EVA सोच रही है...",
    listening: "EVA सुन रही है...",
    startMessage: `"ईवीए" बोलें या बात करने के लिए माइक पर क्लिक करें।`,
  },
  Tamil: {
    placeholder: "EVA-விடம் ஏதாவது கேளுங்கள்...",
    thinking: "EVA யோசித்து கொண்டிருக்கிறது...",
    listening: "EVA கேட்கிறது...",
    startMessage: `"EVA" என்று சொல்லவோ அல்லது மைக் அழுத்தவோ பேசத் தொடங்கலாம்.`,
  },
  Malayalam: {
    placeholder: "EVAയോട് എന്തെങ്കിലും ചോദിക്കൂ...",
    thinking: "EVA ചിന്തിച്ചുകൊണ്ടിരിക്കുന്നു...",
    listening: "EVA ശ്രദ്ധിക്കുന്നു...",
    startMessage: `"EVA" എന്ന് പറയുക അല്ലെങ്കിൽ സംസാരിക്കാൻ മൈക്ക് ക്ലിക്ക് ചെയ്യുക.`,
  },
  Telugu: {
    placeholder: "EVAని ఏదైనా అడగండి...",
    thinking: "EVA ఆలోచిస్తోంది...",
    listening: "EVA వింటోంది...",
    startMessage: `"EVA" అని చెప్పండి లేదా మాట్లాడేందుకు మైక్‌పై క్లిక్ చేయండి.`,
  },
  Kannada: {
    placeholder: "EVAಗೆ ಏನಾದರೂ ಕೇಳಿ...",
    thinking: "EVA ಯೋಚಿಸುತ್ತಿದೆ...",
    listening: "EVA ಆಲಿಸುತ್ತಿದೆ...",
    startMessage: `"EVA" ಎಂದು ಹೇಳಿ ಅಥವಾ ಮಾತನಾಡಲು ಮೈಕ್ ಕ್ಲಿಕ್ ಮಾಡಿ.`,
  },
  Other: {
    placeholder: "Ask EVA something...",
    thinking: "EVA is thinking...",
    listening: "EVA is listening...",
    startMessage: `Say "EVA" or click the mic to start talking.`,
  },
}

const FONT_SIZES = {
  sm: { label: "Small", px: 14 },
  base: { label: "Medium", px: 16 },
  lg: { label: "Large", px: 18 },
  xl: { label: "Extra Large", px: 20 },
}

export default function ChatSection({ language }) {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState("")
  const [lang, setLang] = useState(language)
  const [showLangMenu, setShowLangMenu] = useState(false)
  const [showFontMenu, setShowFontMenu] = useState(false)
  const [fontSize, setFontSize] = useState("base")
  const [isListening, setIsListening] = useState(false)
  const [isEvaTyping, setIsEvaTyping] = useState(false)
  const [wakeListening, setWakeListening] = useState(false)
  const [evaThinking, setEvaThinking] = useState(false)
  const [mediaRecorder, setMediaRecorder] = useState(null)
  const [lastEvaIndex, setLastEvaIndex] = useState(0)
  const [lastImageIndex, setLastImageIndex] = useState(0)
  const [isAtBottom, setIsAtBottom] = useState(true)
  const [isAtTop, setIsAtTop] = useState(true)

  const chatEndRef = useRef(null)
  const containerRef = useRef(null)

  const fetchQuestions = async () => {
    const res = await fetch("http://127.0.0.1:8000/show_questions")
    return res.json()
  }

  const fetchAnswers = async () => {
    const res = await fetch("http://127.0.0.1:8000/show_answer")
    return res.json()
  }

  const fetchImages = async () => {
    const res = await fetch("http://127.0.0.1:8000/show_images")
    return res.json()
  }

  const t = translations[lang] || translations.English

  useEffect(() => {
    const saved = localStorage.getItem("chat_font_size")
    if (saved && FONT_SIZES[saved]) setFontSize(saved)
  }, [])

  useEffect(() => {
    localStorage.setItem("app_language", lang)
  }, [lang])

  useEffect(() => {
    localStorage.setItem("chat_font_size", fontSize)
  }, [fontSize])

  useEffect(() => {
    if (isAtBottom) {
      chatEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }
  }, [messages, isEvaTyping, evaThinking, isListening, wakeListening, isAtBottom])

  useEffect(() => {
    const init = async () => {
      const q = await fetchQuestions()
      const a = await fetchAnswers()
      const i = await fetchImages()
      setLastEvaIndex(Math.min(q.length, a.length, i.length))
    }
    init()
  }, [])

  useEffect(() => {
    const tick = async () => {
      try {
        const r = await fetch("http://127.0.0.1:8000/status")
        const s = await r.json()
        if (s.eva_state === "Listening") {
          setWakeListening(true)
          setEvaThinking(false)
        } else if (s.eva_state === "Answering") {
          setWakeListening(false)
          setEvaThinking(true)
        } else {
          setWakeListening(false)
          setEvaThinking(false)
        }
      } catch {
        // backend unreachable — leave flags as-is
      }
    }
    const id = setInterval(tick, 600)
    tick()
    return () => clearInterval(id)
  }, [])

  useEffect(() => {
    let isMounted = true

    const loadQA = async () => {
      try {
        const questions = await fetchQuestions()
        const answers = await fetchAnswers()
        const images = await fetchImages()

        const q = [...questions].reverse()
        const a = [...answers].reverse()
        const i = [...images].reverse()

        if (q.length > lastEvaIndex && a[lastEvaIndex]) {
          setIsEvaTyping(true)
          setTimeout(() => {
            if (!isMounted) return

            let latestImage = null
            if (i.length > lastImageIndex) {
              latestImage = i[lastImageIndex]
            }

            setMessages((prev) => [
              ...prev,
              { sender: "user", text: q[lastEvaIndex].question },
              {
                sender: "eva",
                text: a[lastEvaIndex].answer,
                image: latestImage
                  ? latestImage.image
                    ? latestImage.image
                    : latestImage.image_base64
                      ? `data:image/png;base64,${latestImage.image_base64}`
                      : null
                  : null,
              },
            ])
            setLastEvaIndex((idx) => idx + 1)

            if (i.length > lastImageIndex) {
              setLastImageIndex((idx) => idx + 1)
            }

            setIsEvaTyping(false)
          }, 2500)
        }
      } catch (err) {
        console.error("Polling failed:", err)
      }
    }

    const interval = setInterval(loadQA, 1000)
    loadQA()

    return () => {
      isMounted = false
      clearInterval(interval)
    }
  }, [lastEvaIndex])

  const handleScroll = () => {
    const el = containerRef.current
    if (!el) return
    const distFromBottom = el.scrollHeight - (el.scrollTop + el.clientHeight)
    setIsAtBottom(distFromBottom < 80)
    setIsAtTop(el.scrollTop < 16)
  }

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  const handleQuestion = async (questionText) => {
    if (!questionText.trim()) return
    setQuestion("")
    setIsEvaTyping(true)

    try {
      await fetch("http://127.0.0.1:8000/recieve_response", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer: questionText, lang }),
      })
    } catch (err) {
      console.error("Error:", err)
    } finally {
      setIsEvaTyping(false)
    }
  }

  const handleMicClick = async () => {
    if (isListening) {
      mediaRecorder?.stop()
      setIsListening(false)
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      const chunks = []

      recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data)
      recorder.onstop = async () => {
        const blob = new Blob(chunks, { type: "audio/wav" })
        const formData = new FormData()
        formData.append("file", blob)
        formData.append("lang", lang)

        setIsEvaTyping(true)

        try {
          await fetch("http://127.0.0.1:8000/upload_audio", {
            method: "POST",
            body: formData,
          })
        } catch (err) {
          console.error("Upload audio error:", err)
        } finally {
          setIsEvaTyping(false)
        }
      }

      recorder.start()
      setMediaRecorder(recorder)
      setIsListening(true)
    } catch {
      alert("Microphone not available.")
    }
  }

  const handleNewChat = async () => {
    if (!window.confirm("Start a new chat? This clears the current conversation.")) return
    try {
      await Promise.all([
        fetch("http://127.0.0.1:8000/delete_questions", { method: "DELETE" }),
        fetch("http://127.0.0.1:8000/delete_answers", { method: "DELETE" }),
        fetch("http://127.0.0.1:8000/delete_images", { method: "DELETE" }),
      ])
    } catch (err) {
      console.error("New chat reset failed:", err)
    }
    setMessages([])
    setLastEvaIndex(0)
    setLastImageIndex(0)
    setQuestion("")
  }

  const renderMessage = (msg, i) => (
    <div
      key={i}
      className={`flex flex-col ${
        msg.sender === "user" ? "items-end" : "items-start"
      } px-2`}
    >
      <div
        className={`max-w-[75%] px-4 py-3 rounded-2xl shadow-sm ${
          msg.sender === "user"
            ? "bg-purple-600 text-white"
            : "bg-zinc-800 text-gray-100"
        }`}
      >
        {msg.text}
      </div>

      {msg.image && (
        <img
          src={msg.image}
          alt="EVA visual"
          className="mt-2 rounded-lg max-w-xs"
        />
      )}
    </div>
  )

  const showStartMessage =
    messages.length === 0 && !isEvaTyping && !evaThinking && !isListening && !wakeListening

  return (
    <div className="flex flex-col h-screen p-4 relative">
      <div className="relative flex-1 min-h-0">
        <div
          ref={containerRef}
          onScroll={handleScroll}
          tabIndex={0}
          role="log"
          aria-live="polite"
          aria-label="EVA chat"
          style={{ fontSize: FONT_SIZES[fontSize].px }}
          className={`h-full overflow-y-auto flex flex-col gap-3 pr-1 focus:outline-none chat-scroll ${
            isAtTop ? "" : "fade-top"
          } ${isAtBottom ? "" : "fade-bottom"}`}
        >
          {showStartMessage && (
            <div className="text-gray-500 text-center my-auto">
              <MessageSquare className="h-8 w-8 mx-auto mb-2" />
              {t.startMessage}
            </div>
          )}

          {messages.map(renderMessage)}

          {isEvaTyping && !evaThinking && (
            <div className="px-2">
              <ThinkingBubble label={t.thinking} />
            </div>
          )}

          {isListening && !wakeListening && (
            <div className="px-2">
              <ListeningBubble label={t.listening} />
            </div>
          )}

          <div ref={chatEndRef} />
        </div>

        {!isAtBottom && (
          <button
            onClick={scrollToBottom}
            aria-label="Jump to latest message"
            className="absolute bottom-3 right-3 flex items-center gap-1 text-xs px-3 py-1.5 rounded-full bg-zinc-800/80 hover:bg-zinc-700/90 text-gray-200 border border-zinc-700 backdrop-blur shadow-lg transition-opacity"
          >
            <ChevronDown size={14} />
            <span>Latest</span>
          </button>
        )}
      </div>

      <div className="flex items-center gap-3 pt-4 border-t sticky bottom-3 bg-transparent">
        <Input
          placeholder={t.placeholder}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleQuestion(question)}
        />

        <Button onClick={() => handleQuestion(question)} ariaLabel="Send message">
          <Send className="h-4 w-4" />
        </Button>

        <Button onClick={handleMicClick} variant="outline" ariaLabel="Toggle microphone">
          <Mic className={isListening || wakeListening ? "text-purple-400" : ""} />
        </Button>

        <Button onClick={handleNewChat} variant="outline" ariaLabel="New chat">
          <MessageSquarePlus className="h-4 w-4" />
        </Button>

        <div className="relative">
          <Button
            onClick={() => {
              setShowFontMenu((p) => !p)
              setShowLangMenu(false)
            }}
            variant="outline"
            ariaLabel="Text size"
          >
            <Type className="h-4 w-4" />
          </Button>

          {showFontMenu && (
            <div className="absolute bottom-14 right-0 bg-zinc-900 border border-zinc-700 rounded-lg shadow-lg w-36 text-sm z-20">
              {Object.entries(FONT_SIZES).map(([key, { label, px }]) => (
                <div
                  key={key}
                  onClick={() => {
                    setFontSize(key)
                    setShowFontMenu(false)
                  }}
                  className={`px-4 py-2 cursor-pointer hover:bg-zinc-800 flex items-center justify-between ${
                    fontSize === key ? "text-purple-400 font-medium" : "text-gray-300"
                  }`}
                >
                  <span style={{ fontSize: px }}>{label}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="relative">
          <Button
            onClick={() => {
              setShowLangMenu((p) => !p)
              setShowFontMenu(false)
            }}
            variant="outline"
            ariaLabel="Language"
          >
            <LanguagesIcon className="h-4 w-4" />
          </Button>

          {showLangMenu && (
            <div className="absolute bottom-14 right-0 bg-zinc-900 border border-zinc-700 rounded-lg shadow-lg w-32 text-sm z-20">
              {["English", "Hindi", "Tamil", "Malayalam", "Telugu", "Kannada"].map((l) => (
                <div
                  key={l}
                  onClick={() => {
                    setLang(l)
                    setShowLangMenu(false)
                  }}
                  className={`px-4 py-2 cursor-pointer hover:bg-zinc-800 ${
                    lang === l ? "text-purple-400 font-medium" : "text-gray-300"
                  }`}
                >
                  {l}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {wakeListening && <FullScreenStatus mode="listening" label={t.listening} />}
      {evaThinking && <FullScreenStatus mode="thinking" label={t.thinking} />}

      <style jsx>{`
        .chat-scroll::-webkit-scrollbar {
          width: 6px;
        }
        .chat-scroll::-webkit-scrollbar-track {
          background: transparent;
        }
        .chat-scroll::-webkit-scrollbar-thumb {
          background: rgba(168, 85, 247, 0);
          border-radius: 9999px;
          transition: background 0.2s ease;
        }
        .chat-scroll:hover::-webkit-scrollbar-thumb {
          background: rgba(168, 85, 247, 0.35);
        }
        .chat-scroll {
          scrollbar-width: thin;
          scrollbar-color: transparent transparent;
        }
        .chat-scroll:hover {
          scrollbar-color: rgba(168, 85, 247, 0.35) transparent;
        }
        .fade-top {
          mask-image: linear-gradient(
            to bottom,
            transparent 0,
            black 32px,
            black 100%
          );
          -webkit-mask-image: linear-gradient(
            to bottom,
            transparent 0,
            black 32px,
            black 100%
          );
        }
        .fade-bottom {
          mask-image: linear-gradient(
            to top,
            transparent 0,
            black 32px,
            black 100%
          );
          -webkit-mask-image: linear-gradient(
            to top,
            transparent 0,
            black 32px,
            black 100%
          );
        }
        .fade-top.fade-bottom {
          mask-image: linear-gradient(
            to bottom,
            transparent 0,
            black 32px,
            black calc(100% - 32px),
            transparent 100%
          );
          -webkit-mask-image: linear-gradient(
            to bottom,
            transparent 0,
            black 32px,
            black calc(100% - 32px),
            transparent 100%
          );
        }
      `}</style>
    </div>
  )
}
