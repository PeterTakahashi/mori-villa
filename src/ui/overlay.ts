import { PRESETS } from "../world/environment";
import { VIEWS, type Viewpoint } from "../ui/tour";

export interface Overlay {
  setProgress(v: number): void;
  reveal(): void;
  setView(index: number): void;
  setPreset(id: string): void;
  setCinema(on: boolean): void;
  hideHint(): void;
}

export function createOverlay(handlers: {
  onView: (index: number) => void;
  onPreset: (id: string) => void;
}): Overlay {
  const loader = document.getElementById("loader")!;
  const bar = loader.querySelector<HTMLElement>(".loader-bar i")!;
  const ui = document.getElementById("ui")!;
  const hoursEl = document.getElementById("hours")!;
  const tourEl = document.getElementById("tour")!;
  const hint = document.getElementById("hint")!;
  const cta = document.getElementById("cta") as HTMLButtonElement;

  const hourButtons = PRESETS.map((p) => {
    const b = document.createElement("button");
    b.textContent = p.label;
    b.setAttribute("aria-pressed", "false");
    b.addEventListener("click", () => handlers.onPreset(p.id));
    hoursEl.appendChild(b);
    return b;
  });

  const tourButtons = VIEWS.map((v: Viewpoint, i: number) => {
    const b = document.createElement("button");
    b.textContent = v.label;
    b.setAttribute("aria-current", "false");
    b.addEventListener("click", () => handlers.onView(i));
    tourEl.appendChild(b);
    return b;
  });

  cta.addEventListener("click", () => {
    cta.textContent = "ご連絡先を確認しました";
    cta.classList.add("sent");
    cta.disabled = true;
  });

  return {
    setProgress(v) {
      bar.style.width = `${Math.round(v * 100)}%`;
    },
    reveal() {
      loader.classList.add("done");
      ui.classList.add("ready");
      window.setTimeout(() => hint.classList.remove("hide"), 900);
    },
    setView(index) {
      tourButtons.forEach((b, i) => b.setAttribute("aria-current", String(i === index)));
    },
    setPreset(id) {
      hourButtons.forEach((b, i) => b.setAttribute("aria-pressed", String(PRESETS[i].id === id)));
    },
    setCinema(on) {
      ui.classList.toggle("cinema", on);
    },
    hideHint() {
      hint.classList.add("hide");
    },
  };
}
