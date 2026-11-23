import type { Timestamp } from "@bufbuild/protobuf/wkt";

export function speakText(text: string) {
  // 1. Check if the browser supports the Speech Synthesis API
  if ('speechSynthesis' in window) {
    // 2. Create a new speech instance containing the text
    const utterance = new SpeechSynthesisUtterance(text);
    
    // 3. Optional adjustments
    utterance.rate = 1.0;  // Speed: 0.1 to 10
    utterance.pitch = 1.0; // Pitch: 0 to 2
    utterance.volume = 1.0; // Volume: 0 to 1
    
    // 4. Instruct the browser to speak
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  } else {
    console.error("Text-to-speech not supported in this browser.");
  }
}


export function timeAgo(createdAt: Timestamp | undefined): string {
  if (!createdAt) {
    return 'Unknown time';
  }

  const elapsedMinutes = Math.max(0, Math.floor((Date.now() - toMillis(createdAt)) / 60_000));

  if (elapsedMinutes >= 24 * 60) {
    const days = Math.floor(elapsedMinutes / (24 * 60));
    return `${days} ${days === 1 ? 'day' : 'days'} ago`;
  }

  if (elapsedMinutes >= 60) {
    const hours = Math.floor(elapsedMinutes / 60);
    return `${hours} ${hours === 1 ? 'hour' : 'hours'} ago`;
  }

  const minutes = Math.max(1, elapsedMinutes);
  return `${minutes} ${minutes === 1 ? 'minute' : 'minutes'} ago`;
}

function toMillis(timestamp: Timestamp): number {
  return Number(timestamp.seconds) * 1000 + timestamp.nanos / 1_000_000;
}

