"use client";

import { forwardRef, useCallback, useEffect, useImperativeHandle, useRef } from "react";

// Logical drawing resolution. This is the resolution of the exported PNG,
// independent of how large the canvas is displayed on screen.
export const CANVAS_SIZE = 280;
const STROKE_WIDTH = 16;

type Point = { x: number; y: number };

export type DigitCanvasHandle = {
  toDataURL: () => string | null;
  clear: () => void;
  undo: () => void;
  isEmpty: () => boolean;
  getInputMethod: () => string;
};

type Props = {
  active?: boolean;
  onFocus?: () => void;
  onInkChange?: (hasInk: boolean) => void;
};

const DigitCanvas = forwardRef<DigitCanvasHandle, Props>(function DigitCanvas(
  { active, onFocus, onInkChange },
  ref,
) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const strokesRef = useRef<Point[][]>([]);
  const drawingRef = useRef(false);
  const inputMethodRef = useRef("mouse");

  const redraw = useCallback(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, CANVAS_SIZE, CANVAS_SIZE);
    ctx.lineWidth = STROKE_WIDTH;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#000000";
    for (const stroke of strokesRef.current) {
      if (stroke.length === 0) continue;
      ctx.beginPath();
      ctx.moveTo(stroke[0].x, stroke[0].y);
      if (stroke.length === 1) {
        ctx.lineTo(stroke[0].x + 0.1, stroke[0].y + 0.1);
      } else {
        for (let i = 1; i < stroke.length; i += 1) ctx.lineTo(stroke[i].x, stroke[i].y);
      }
      ctx.stroke();
    }
  }, []);

  useEffect(() => {
    redraw();
  }, [redraw]);

  const toLocalPoint = (clientX: number, clientY: number): Point => {
    const rect = canvasRef.current!.getBoundingClientRect();
    return {
      x: (clientX - rect.left) * (CANVAS_SIZE / rect.width),
      y: (clientY - rect.top) * (CANVAS_SIZE / rect.height),
    };
  };

  const notifyInk = () => {
    onInkChange?.(strokesRef.current.some((s) => s.length > 0));
  };

  const onPointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.preventDefault();
    onFocus?.();
    drawingRef.current = true;
    inputMethodRef.current = e.pointerType || "mouse";
    e.currentTarget.setPointerCapture?.(e.pointerId);
    strokesRef.current.push([toLocalPoint(e.clientX, e.clientY)]);
    redraw();
    notifyInk();
  };

  const onPointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) return;
    e.preventDefault();
    const stroke = strokesRef.current[strokesRef.current.length - 1];
    stroke.push(toLocalPoint(e.clientX, e.clientY));
    redraw();
  };

  const endStroke = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) return;
    e.preventDefault();
    drawingRef.current = false;
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    notifyInk();
  };

  useImperativeHandle(ref, () => ({
    toDataURL: () => {
      if (!strokesRef.current.some((s) => s.length > 0)) return null;
      return canvasRef.current?.toDataURL("image/png") ?? null;
    },
    clear: () => {
      strokesRef.current = [];
      redraw();
      notifyInk();
    },
    undo: () => {
      strokesRef.current.pop();
      redraw();
      notifyInk();
    },
    isEmpty: () => !strokesRef.current.some((s) => s.length > 0),
    getInputMethod: () => inputMethodRef.current,
  }));

  return (
    <canvas
      ref={canvasRef}
      width={CANVAS_SIZE}
      height={CANVAS_SIZE}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={endStroke}
      onPointerCancel={endStroke}
      onPointerLeave={endStroke}
      className={`digit-canvas bg-white rounded-xl w-[88px] h-[88px] sm:w-[104px] sm:h-[104px] cursor-crosshair ${
        active ? "ring-2 ring-brand" : "ring-1 ring-line"
      }`}
      aria-label="Digit drawing canvas"
    />
  );
});

export default DigitCanvas;
