import type { ButtonHTMLAttributes, PropsWithChildren } from "react";
import { useLayoutEffect, useRef } from "react";
import type { Art } from "../scenes/catalog";

export type IconName =
  | "alarm"
  | "layers"
  | "history"
  | "sun"
  | "sunrise"
  | "moon"
  | "settings"
  | "play"
  | "pause"
  | "skip"
  | "plus"
  | "minus"
  | "more"
  | "close"
  | "trash"
  | "edit"
  | "tag"
  | "calendar"
  | "repeat"
  | "down"
  | "check"
  | "warning"
  | "stop"
  | "eye"
  | "search";

export function Icon({ name }: { name: IconName }) {
  return (
    <svg aria-hidden="true">
      <use href={`#${name}`} />
    </svg>
  );
}

export function IconButton({
  icon,
  label,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { icon: IconName; label: string }) {
  return (
    <button
      type="button"
      className={`icon ${className}`}
      aria-label={label}
      title={label}
      {...props}
    >
      <Icon name={icon} />
    </button>
  );
}

export function Brand({ onHome }: { onHome?: () => void }) {
  const logo = (
    <>
      <svg viewBox="0 0 38 34" width="38" height="34" aria-hidden="true">
        <defs>
          <linearGradient id="gold" x2="0" y2="1">
            <stop stopColor="#ffce88" />
            <stop offset="1" stopColor="#ff8864" />
          </linearGradient>
        </defs>
        <path fill="url(#gold)" d="M6 22a13 13 0 0 1 26 0Z" />
        <path
          fill="none"
          stroke="currentColor"
          strokeWidth="2.55"
          strokeLinecap="round"
          d="M2.5 25.8h33M10 30.4h18M19 2v3M8 5.4 10 8M30 5.4 28 8M1.8 14l2.3 1M36.2 14l-2.3 1"
        />
      </svg>
      Huerise
    </>
  );
  return onHome ? (
    <button type="button" className="brand" aria-label="Huerise – Wecker" onClick={onHome}>
      {logo}
    </button>
  ) : (
    <span className="brand">{logo}</span>
  );
}

export function ArtImage({ art, className = "landscape" }: { art: Art; className?: string }) {
  return <img className={className} src={`/assets/${art}.webp`} alt="" draggable={false} />;
}

export function Dot() {
  return <span className="dot">·</span>;
}

export function Sheet({
  id,
  titleId,
  onClose,
  describedBy,
  children,
}: PropsWithChildren<{
  id: string;
  titleId: string;
  onClose: () => void;
  describedBy?: string;
}>) {
  const ref = useRef<HTMLDialogElement>(null);
  const start = useRef(0);
  useLayoutEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    dialog.showModal();
    dialog.querySelector<HTMLElement>("[data-initial]")?.focus({ preventScroll: true });
    return () => dialog.close();
  }, []);
  return (
    <dialog
      id={id}
      ref={ref}
      aria-labelledby={titleId}
      aria-describedby={describedBy}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      {id !== "confirmDelete" && (
        <div
          className="sheet-handle"
          aria-hidden="true"
          onPointerDown={(event) => {
            if (!event.isPrimary) return;
            start.current = event.clientY;
            event.currentTarget.setPointerCapture(event.pointerId);
          }}
          onPointerMove={(event) => {
            if (ref.current && event.currentTarget.hasPointerCapture(event.pointerId))
              ref.current.style.translate = `0 ${Math.max(0, event.clientY - start.current)}px`;
          }}
          onPointerUp={(event) => {
            if (
              event.currentTarget.hasPointerCapture(event.pointerId) &&
              event.clientY - start.current > 85
            )
              onClose();
          }}
          onLostPointerCapture={() => {
            if (ref.current) ref.current.style.translate = "";
          }}
        />
      )}
      {children}
    </dialog>
  );
}

export function SheetTitle({
  id,
  children,
  onClose,
}: PropsWithChildren<{ id: string; onClose: () => void }>) {
  return (
    <div className="dialog-head">
      <h2 id={id}>{children}</h2>
      <IconButton icon="close" label="Schließen" onClick={onClose} />
    </div>
  );
}

export function Feedback({ children }: PropsWithChildren) {
  return (
    <p role="alert" className="feedback">
      <Icon name="warning" />
      <span>{children}</span>
    </p>
  );
}
