import { useEffect, useRef } from "react";
export function Orb() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = ref.current!.getContext("2d")!;
    ctx.translate(500, 500);
    for (let j = 0; j < 156; j++) {
      const v = (j / 155) * Math.PI;
      for (let i = 0; i < 340; i++) {
        const u = (i / 340) * 2 * Math.PI;
        const r =
          356 +
          36 * Math.sin(3 * u + 4 * v) * Math.sin(v) ** 2 +
          23 * Math.cos(7 * v + 2 * u) * Math.sin(v);
        const x = Math.sin(v) * Math.cos(u) * r,
          y = Math.cos(v) * r,
          z = Math.sin(v) * Math.sin(u) * r;
        const a = y * 0.86 - z * 0.51,
          b = y * 0.51 + z * 0.86;
        ctx.fillStyle =
          "hsla(" +
          (172 + (65 * (x + 370)) / 740 + (32 * a) / 400) +
          ",95%," +
          (68 + 15 * Math.sin(v * 9 + u)) +
          "%," +
          (b < 0 ? 0.13 : 0.82) +
          ")";
        const s = b < 0 ? 1.45 : 2.5;
        ctx.fillRect(0.9 * x + 0.436 * a, 0.9 * a - 0.436 * x, s, s);
      }
    }
  }, []);
  return (
    <div className="orb">
      <canvas ref={ref} width="1000" height="1000" />
    </div>
  );
}
