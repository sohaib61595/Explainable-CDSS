import React, { useState } from "react";
import { Mic, Volume2, VolumeX, Printer, Heart, Apple, Dumbbell } from "lucide-react";

export default function PatientCounselling({ patient, prediction }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [lang, setLang] = useState("ur");

  const name = patient?.name || "Simulation Patient";
  const nameUrdu = patient?.nameUrdu || "محترم مریض";
  const primary = prediction?.primary_disease || prediction?.primary;
  const prob = primary?.prob ?? "N/A";
  const conditionName = primary?.name || "the evaluated health condition";

  const urduDialogue = `محترم ${nameUrdu}، آپ کی طبی علامات اور بنیادی ٹیسٹ کے مطابق، ${conditionName} کے لیے کمپیوٹر اسسٹنٹ کا تخمینہ ${prob} فیصد ہے (یعنی 100 میں سے ${prob} ملتے جلتے کیسز)۔ یہ کوئی حتمی تشخیص نہیں ہے؛ براہِ کرم اپنی خوراک، ورزش اور کسی بھی دوا سے متعلق مکمل رہنمائی کے لیے اپنے معالج سے تفصیلی مشورہ کریں۔`;

  const englishDialogue = `For simulation case ${name}, the clinical decision support assistant estimates a probability of ${prob}% (${prob} out of 100 similar profiles) for ${conditionName}. In accordance with §9 governance, this is an informational risk estimate—not a medical diagnosis or treatment plan. Discuss confirmatory testing and personalized next steps directly with your doctor.`;

  const handleSpeech = () => {
    if (!window.speechSynthesis) {
      alert("Text-to-speech is not supported on this runtime.");
      return;
    }
    if (isPlaying) {
      window.speechSynthesis.cancel();
      setIsPlaying(false);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(lang === "ur" ? urduDialogue : englishDialogue);
    utterance.lang = lang === "ur" ? "ur-PK" : "en-US";
    utterance.rate = 0.95;
    utterance.onend = () => setIsPlaying(false);
    utterance.onerror = () => setIsPlaying(false);
    setIsPlaying(true);
    window.speechSynthesis.speak(utterance);
  };

  return (
    <div className="flex flex-col gap-6 w-full">
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Mic className="w-5 h-5 text-primary" />
            <h1 className="text-xl font-bold text-on-surface">
              Shared Decision Communication &amp; Health Literacy Desk
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Natural-frequency bilingual risk explanation scripts (Urdu / English) without autonomous prescribing (§9).
          </p>
        </div>

        <button
          onClick={() => window.print()}
          className="flex items-center gap-1.5 px-3 py-2 rounded bg-surface-container-low hover:bg-surface-container text-on-surface border border-outline-variant text-xs font-semibold"
        >
          <Printer className="w-4 h-4" />
          <span>Print Summary Card</span>
        </button>
      </div>

      <div className="bg-white p-6 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-4">
        <div className="flex items-center justify-between pb-3 border-b border-outline-variant">
          <span className="text-xs font-bold uppercase tracking-wider text-primary">
            Risk Discussion Dialogue Script (§9 Compliant)
          </span>
          <div className="flex items-center gap-3">
            <div className="flex bg-surface-container-low p-0.5 rounded border border-outline-variant text-xs">
              <button
                onClick={() => setLang("ur")}
                className={`px-3 py-1 rounded font-urdu font-bold ${
                  lang === "ur" ? "bg-white text-primary shadow-xs" : "text-outline"
                }`}
              >
                اردو
              </button>
              <button
                onClick={() => setLang("en")}
                className={`px-3 py-1 rounded font-bold ${
                  lang === "en" ? "bg-white text-primary shadow-xs" : "text-outline"
                }`}
              >
                English
              </button>
            </div>

            <button
              onClick={handleSpeech}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold border transition-all ${
                isPlaying
                  ? "bg-rose-50 text-rose-700 border-rose-300"
                  : "bg-surface-container-low text-primary border-outline-variant hover:bg-surface-container"
              }`}
            >
              {isPlaying ? (
                <>
                  <VolumeX className="w-4 h-4" />
                  <span>Stop Audio</span>
                </>
              ) : (
                <>
                  <Volume2 className="w-4 h-4" />
                  <span>Synthesize Voice</span>
                </>
              )}
            </button>
          </div>
        </div>

        <div className="p-6 rounded-lg bg-surface-container-low border border-outline-variant">
          {lang === "ur" ? (
            <p className="font-urdu text-right text-lg text-on-surface leading-loose">
              {urduDialogue}
            </p>
          ) : (
            <p className="text-on-surface text-sm leading-relaxed">{englishDialogue}</p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-2">
          <div className="flex items-center gap-2 text-rose-700 font-bold text-sm">
            <Heart className="w-4 h-4" />
            <span>1. General WHO PEN Nutrition Discussion</span>
          </div>
          <p className="text-xs text-on-surface-variant leading-relaxed">
            WHO PEN primary care materials emphasize discussing reduced dietary sodium intake and minimizing high-salt/processed foods with patients during counseling.
          </p>
        </div>

        <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-2">
          <div className="flex items-center gap-2 text-emerald-700 font-bold text-sm">
            <Apple className="w-4 h-4" />
            <span>2. Glycemic &amp; Lipid Literacy</span>
          </div>
          <p className="text-xs text-on-surface-variant leading-relaxed">
            Clinicians can use local food comparisons (whole grains vs refined sugars and saturated ghee) tailored to the patient's comorbidities.
          </p>
        </div>

        <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-2">
          <div className="flex items-center gap-2 text-primary font-bold text-sm">
            <Dumbbell className="w-4 h-4" />
            <span>3. Activity Clearance by Clinician</span>
          </div>
          <p className="text-xs text-on-surface-variant leading-relaxed">
            Physical activity guidance must be cleared individually by the treating clinician, especially if exertional dyspnea or reduced LVEF is present.
          </p>
        </div>
      </div>
    </div>
  );
}
