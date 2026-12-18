"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import type { JobSlotKey } from "@/lib/types";

type Slot = { key: JobSlotKey; name: string; url: string; thumb: string };
export function ModelCompare({slots, sample, onSelect}: {
  slots: Slot[]; sample?: string; onSelect: (key: JobSlotKey) => void;
}) {
  const [pair, setPair] = useState(false);
  const [left, setLeft] = useState(slots[0].key);
  const [right, setRight] = useState(slots[1].key);
  const [zoom, setZoom] = useState(1);
  const [center, setCenter] = useState([50,50]);
  const shown = pair ? [slots.find(s => s.key === left) || slots[0], slots.find(s => s.key === right) || slots[1]] : slots;
  return <div className="mt-2 space-y-2 text-xs">
    <div className="flex flex-wrap items-center gap-2">
      <button className="rounded-md border px-2 py-1" onClick={() => setPair(!pair)}>{pair ? "返回网格" : "双图对比"}</button>
      {pair && [1,2,4].map(z => <button key={z} aria-pressed={zoom === z} onClick={() => setZoom(z)}
        className="rounded-md px-2 py-1 aria-pressed:bg-primary-soft">{z}×</button>)}
      {pair && <span>移到细节处同步放大</span>}
      {sample && <a href={api.imgUrl(sample)} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1">
        <img alt="产品小样" className="size-8 rounded object-cover" src={api.imgUrl(sample)}/>小样
      </a>}
    </div>
    <div className="grid grid-cols-2 gap-2">
      {shown.map((s,i) => <div key={pair ? i : s.key} className="min-w-0 space-y-1">
        {pair && <select aria-label={i ? "右图" : "左图"} className="w-full rounded border bg-card p-1" value={s.key}
          onChange={e => (i ? setRight : setLeft)(e.target.value as JobSlotKey)}>
          {slots.map(o => <option key={o.key} value={o.key}>{o.name}</option>)}
        </select>}
        <button aria-label={"查看 " + s.name} onClick={() => onSelect(s.key)}
          onPointerMove={e => {
            if (!pair || zoom === 1) return;
            const r = e.currentTarget.getBoundingClientRect();
            setCenter([(e.clientX-r.left)*100/r.width,(e.clientY-r.top)*100/r.height]);
          }}
          className="relative block aspect-[4/3] w-full overflow-hidden rounded-lg bg-muted">
          <img alt={s.name} loading="lazy" draggable={false} src={api.imgUrl(pair && zoom > 1 ? s.url : s.thumb)}
            className="size-full object-contain" style={pair ? {transform: "scale("+zoom+")",transformOrigin:center.join("% ")+"%"} : undefined}/>
        </button>
        <div className="flex justify-between gap-1"><button onClick={() => onSelect(s.key)}>{s.name} · 查看</button>
          <a href={api.imgUrl(s.url)} download>下载</a></div>
      </div>)}
    </div>
  </div>;
}
