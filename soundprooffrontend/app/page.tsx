"use client";

import { useRef, useState } from "react";
import { Mic, Square, Upload, Loader2 } from "lucide-react";

type Intent = {
  confidence: number;
  label: string;
  matched_example: string;
};


export default function AudioRecorder() {
  const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL;

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  const [isRecording, setIsRecording] = useState(false);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioURL, setAudioURL] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const [intent, setIntent] = useState<Intent | null>(null);
  const [transcript, setTranscript] = useState("");

  const startRecording = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mediaRecorder = new MediaRecorder(stream);

    chunksRef.current = [];
    mediaRecorderRef.current = mediaRecorder;

    mediaRecorder.ondataavailable = (e) => chunksRef.current.push(e.data);
    mediaRecorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      setAudioBlob(blob);
      setAudioURL(URL.createObjectURL(blob));
    };

    mediaRecorder.start();
    setIsRecording(true);
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    setIsRecording(false);
  };

  const submitAudio = async () => {
    if (!audioBlob) return;

    setIsUploading(true);

    const formData = new FormData();
    formData.append("file", audioBlob, "recording.webm");

    const res = await fetch("/api/transcript", {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      setIsUploading(false);
      console.error("Failed to upload audio");
      return;
    }

    const data = await res.json();
    setTranscript(data.transcript);
    setIntent(data.intent);
    setIsUploading(false);
  };

  return (
    <div className="max-w-2xl mx-auto mt-12 space-y-6">
      {/* Recorder Card */}
      <div className="rounded-2xl border bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold mb-4">Record your audio</h2>

        <div className="flex items-center gap-4">
          {!isRecording ? (
            <button
              onClick={startRecording}
              className="flex items-center gap-2 rounded-full bg-black px-6 py-3 text-white hover:bg-gray-800 transition"
            >
              <Mic size={18} />
              Start recording
            </button>
          ) : (
            <button
              onClick={stopRecording}
              className="flex items-center gap-2 rounded-full bg-red-600 px-6 py-3 text-white hover:bg-red-700 transition"
            >
              <Square size={18} />
              Stop recording
            </button>
          )}
        </div>

        {audioURL && (
          <div className="mt-6 space-y-4">
            <audio src={audioURL} controls className="w-full" />

            <button
              onClick={submitAudio}
              disabled={isUploading}
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {isUploading ? (
                <Loader2 className="animate-spin" size={16} />
              ) : (
                <Upload size={16} />
              )}
              Submit for processing
            </button>
          </div>
        )}
      </div>

      {/* Intent */}
      {intent && (
        <div className="rounded-2xl border bg-white p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-3">Intent</h3>
          <p 
            className="text-sm w-full rounded-lg border p-3 text-sm resize-none focus:outline-none">
            {intent.label} <span className="text-gray-500">({(intent.confidence * 100).toFixed(1)}%)</span>
          </p>
        </div>
      )}

      {/* Transcript */}
      {transcript && (
        <div className="rounded-2xl border bg-white p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-3">Transcript</h3>
          <textarea
            value={transcript}
            readOnly
            className="w-full min-h-[160px] rounded-lg border p-3 text-sm resize-none focus:outline-none"
          />
        </div>
      )}
    </div>
  );
}
