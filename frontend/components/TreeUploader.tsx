"use client";

import { useCallback, useState } from "react";

import { CROPS } from "@/lib/crops";
import { CountySelector } from "./CountySelector";
import { analyzeTrees } from "@/lib/api";
import type { TreeAnalysisResult } from "@/types/trees";

const COUNTIES = [
  "Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Nyeri",
  "Meru", "Bomet", "Kirinyaga", "Nyandarua", "Kericho", "Murang'a",
];

interface TreeUploaderProps {
  onResult: (result: TreeAnalysisResult) => void;
  onLoading: (loading: boolean) => void;
}

export function TreeUploader({ onResult, onLoading }: TreeUploaderProps) {
  const [dragOver, setDragOver] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [farmerId, setFarmerId] = useState("");
  const [county, setCounty] = useState("Nairobi");
  const [landAcres, setLandAcres] = useState("");
  const [cropType, setCropType] = useState("Tea");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");

  const handleFile = useCallback((f: File) => {
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(f.type)) {
      setError("Please upload JPEG, PNG, or WEBP images only.");
      return;
    }
    if (f.size > 20 * 1024 * 1024) {
      setError("Image must be under 20MB.");
      return;
    }
    setError("");
    setFile(f);
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  const submit = async () => {
    if (!file) {
      setError("Please select an image.");
      return;
    }
    setError("");
    onLoading(true);
    try {
      const fd = new FormData();
      fd.append("image", file);
      if (farmerId) fd.append("farmerId", farmerId);
      fd.append("county", county);
      if (landAcres) fd.append("landAcres", landAcres);
      fd.append("cropType", cropType);
      if (notes) fd.append("notes", notes);
      const result = await analyzeTrees(fd);
      onResult(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      onLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 transition-colors ${
          dragOver ? "border-primary bg-primary/5" : "border-gray-300"
        }`}
      >
        <svg className="mb-4 h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
        <p className="mb-2 text-sm font-medium text-gray-700">
          Drag &amp; drop farm image here, or click to browse
        </p>
        <p className="mb-4 text-xs text-gray-500">JPEG / PNG / WEBP / max 20 MB</p>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          id="tree-upload"
          onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
        />
        <label
          htmlFor="tree-upload"
          className="cursor-pointer rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white hover:bg-secondary"
        >
          Choose File
        </label>
        {file && <p className="mt-3 text-sm text-secondary">{file.name}</p>}
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <Field label="Farmer ID">
          <input
            value={farmerId}
            onChange={(e) => setFarmerId(e.target.value)}
            className="w-full rounded-lg border border-border px-3 py-2 text-sm"
            placeholder="F-001"
          />
        </Field>
        <Field label="County">
          <CountySelector counties={COUNTIES} value={county} onChange={setCounty} />
        </Field>
        <Field label="Land Size (acres)">
          <input
            type="number"
            value={landAcres}
            onChange={(e) => setLandAcres(e.target.value)}
            className="w-full rounded-lg border border-border px-3 py-2 text-sm"
            placeholder="2.5"
            min="0"
            step="0.1"
          />
        </Field>
        <Field label="Crop Type">
          <select
            value={cropType}
            onChange={(e) => setCropType(e.target.value)}
            className="w-full rounded-lg border border-border px-3 py-2 text-sm"
          >
            {CROPS.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </Field>
      </div>

      <Field label="Notes">
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          className="mt-1 w-full rounded-lg border border-border px-3 py-2 text-sm"
          placeholder="Additional context for analysis..."
        />
      </Field>

      {error && <p className="mt-4 text-sm text-danger">{error}</p>}

      <button
        onClick={submit}
        disabled={!file}
        className="mt-6 w-full rounded-lg bg-primary px-4 py-3 font-medium text-white hover:bg-secondary disabled:opacity-50 sm:w-auto"
      >
        Analyze Canopy
      </button>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="mb-1 block text-sm font-medium text-gray-700">{label}</label>
      {children}
    </div>
  );
}
