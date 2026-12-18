"use client";

import { names, sizes, outputSize } from "@/lib/banana";
import { useState } from "react";
import { ChevronDown, Cuboid, Globe2, Sparkles } from "lucide-react";
import type { GenParams, ModelKey, OptionsView, SDOptions } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

function OutputField({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="flex min-w-0 flex-col gap-1.5">
      <span className="text-[11.5px] font-semibold text-muted-foreground">{label}</span>
      <Select value={value} onValueChange={(next) => onChange(next ?? "")}>
        <SelectTrigger className="h-10 w-full rounded-[10px] bg-card text-[13px]">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option} value={option}>{option}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </label>
  );
}

export function OutputForm({
  options,
  params,
  modelTargets,
  sdOptions,
  sdEnabled,
  onParams,
  onModelTargets,
  onSDOptions,
}: {
  options: OptionsView;
  params: GenParams;
  modelTargets: ModelKey[];
  sdOptions: SDOptions;
  sdEnabled: boolean;
  onParams: (patch: Partial<GenParams>) => void;
  onModelTargets: (models: ModelKey[]) => void;
  onSDOptions: (patch: Partial<SDOptions>) => void;
}) {
  const [saved, setSaved] = useState<null | Pick<GenParams, "resolution" | "output_sizes"> & {keys: ModelKey[]}>(() => {
    try {
      const data = JSON.parse(localStorage.getItem("floor.banana.preset") || "null");
      return Array.isArray(data?.keys) && data.keys.every((k: string) => Object.hasOwn(names,k)) ? data : null;
    } catch { return null; }
  });
  const lockedPhoto = params.workflow_mode.includes("橱柜") && params.cabinet?.mode === "原款家具换饰面";
  const [sdOpen, setSdOpen] = useState(false);
  const isFree = params.workflow_mode.includes("自由创作");
  const hideSD = isFree || params.workflow_mode.includes("橱柜");
  const isSphere = params.workflow_mode.includes("球面效果图");

  const unavailable = (key: ModelKey) => options.unavailable_models?.includes(key) ||
    (key === "sd35" && (!sdEnabled || !params.workflow_mode.includes("纯效果图")));
  const modelCard = (key: ModelKey) => {
    const active = modelTargets.includes(key);
    const reason = unavailable(key) ? key === "sd35" ? "仅限启用 SD 的纯效果图" : "请切换 Google 直连" : "";
    return (
      <button key={key} type="button" aria-pressed={active} title={reason || names[key]}
        disabled={!!reason && !active} onClick={() => toggleModel(key)}
        className={cn("flex min-w-0 items-center justify-between gap-1 rounded-xl border px-2.5 py-2.5 text-xs font-semibold transition-colors disabled:opacity-50",
          active ? "border-primary bg-primary-soft text-accent-foreground" : "bg-card hover:bg-accent",
          key === "sd35" && "col-span-2")}>
        <span className="text-left">{active && "✓ "}{names[key]}</span>
        <span className="text-[10px] font-medium text-muted-foreground">{reason ? "不可用" : (sizes(key).length === 1 ? "仅 " : "最高 ") + sizes(key).at(-1)}</span>
      </button>
    );
  };
  const presets: [string, ModelKey[]][] = [
    ["日常", ["b2", "pro"]], ["新版", ["b3", "b21"]], ["精细", ["b3", "pro"]],
    ["四模对比", ["b3", "b21", "pro", "b2"]],
  ];
  const allowed = options.resolutions.filter(size => modelTargets.some(k => sizes(k).includes(size)));
  const toggleModel = (key: ModelKey) => {
    const selected = modelTargets.includes(key);
    const disabled = key === "sd35" && !selected && (!sdEnabled || !params.workflow_mode.includes("纯效果图"));
    if (disabled) return;
    const next = selected ? modelTargets.filter((model) => model !== key) : [...modelTargets, key];
    if (params.resolution === "8K" && !next.includes("b3")) onParams({resolution: "4K"});
    onModelTargets(next);
  };

  if (isSphere) {
    return (
      <div className="space-y-3">
        <div className="rounded-xl border border-primary/35 bg-primary-soft p-3.5">
          <div className="flex items-start gap-3">
            <div className="flex size-10 flex-none items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <Globe2 size={19} />
            </div>
            <div className="min-w-0">
              <div className="text-[13px] font-extrabold text-foreground">双引擎球面候选</div>
              <p className="mt-1 text-[11.5px] leading-relaxed text-muted-foreground">
                B2 与 GPT Image 2 各生成一张同球心 3×2 六面图集，再由本地算法拆成六面并合成全景。
              </p>
            </div>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2">
            <div className="rounded-lg border border-border bg-card px-3 py-2.5">
              <div className="flex items-center gap-1.5 text-[11.5px] font-bold"><Sparkles size={13} />B2</div>
              <div className="mt-1 text-[10.5px] text-muted-foreground">六面图集候选 A</div>
            </div>
            <div className="rounded-lg border border-border bg-card px-3 py-2.5">
              <div className="flex items-center gap-1.5 text-[11.5px] font-bold"><Sparkles size={13} />GPT Image 2</div>
              <div className="mt-1 text-[10.5px] text-muted-foreground">六面图集候选 B</div>
            </div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2 text-[11px]">
          <div className="rounded-xl border border-border bg-card px-3 py-2.5">
            <div className="flex items-center gap-1.5 font-bold text-secondary-foreground"><Cuboid size={13} />中间格式</div>
            <div className="mt-1 leading-relaxed text-muted-foreground">3×2 · 六个 90° 方向</div>
          </div>
          <div className="rounded-xl border border-border bg-card px-3 py-2.5">
            <div className="flex items-center gap-1.5 font-bold text-secondary-foreground"><Globe2 size={13} />最终交付</div>
            <div className="mt-1 leading-relaxed text-muted-foreground">3840×1920 · 2:1 ERP</div>
          </div>
        </div>
        <p className="text-[11px] leading-relaxed text-muted-foreground">
          此模式的引擎、图集比例和 ERP 尺寸为固定合同；点击生成后会先显示费用与两次调用上限，确认后才提交。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-[14px]">
      <div className="space-y-2.5">
        <div className="flex items-center justify-between text-xs font-semibold">
          <span>Nano Banana · 可多选</span><span className="text-muted-foreground">已选 {modelTargets.length} 个</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {presets.map(([label, keys]) => <button key={label} type="button" disabled={keys.some(unavailable)}
            onClick={() => { onModelTargets(keys); onParams({output_sizes: undefined, resolution: keys.includes("b3") ? params.resolution : "4K"}); }}
            className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-medium hover:bg-accent disabled:opacity-40">{label}</button>)}
        </div>
        <div className="flex items-center justify-between text-[11px] text-muted-foreground">
          {saved && !(hideSD && saved.keys.includes("sd35")) && <button type="button" disabled={saved.keys.some(unavailable)} className="disabled:opacity-50"
            onClick={() => {onModelTargets(saved.keys); onParams({output_sizes:saved.output_sizes, resolution:saved.resolution});}}>
            我的组合 · {saved.keys.length} 个
          </button>}
          <button type="button" className="ml-auto disabled:opacity-50" disabled={!modelTargets.length || modelTargets.some(unavailable)}
            onClick={() => {
              const entry = {keys:modelTargets, resolution:params.resolution,output_sizes:params.output_sizes};
              setSaved(entry);
              try { localStorage.setItem("floor.banana.preset",JSON.stringify(entry)); } catch { /* session only */ }
            }}>{saved ? "更新我的组合" : "保存当前组合"}</button>
        </div>
        <div className="grid grid-cols-2 gap-2">
          {(["b3","b21","pro","b2","lite","b1"] as ModelKey[]).map(modelCard)}
          {!hideSD && modelCard("sd35")}
        </div>
        {!options.furniture_resurface ? <p role="status" className="rounded-lg bg-primary-soft p-2 text-xs">
          后端仍为旧版本，请重启 Floor Engine。重启后将自动更新可选模型。
        </p> : !!options.unavailable_models?.length && <p className="text-xs text-muted-foreground">当前 Fal 线路仅开放已配置端点的模型，其他型号可切换 Google 直连。</p>}
      </div>

      <div className="grid grid-cols-2 gap-[11px]">
        {lockedPhoto ? <div className="text-xs text-muted-foreground">画面比例
          <div className="mt-1.5 rounded-lg border bg-muted p-2">匹配家具原图</div>
        </div> : <OutputField
          label="画面比例"
          value={params.aspect_ratio || options.aspect_ratios[0]}
          options={options.aspect_ratios}
          onChange={(aspect_ratio) => onParams({ aspect_ratio })}
        />}
        <OutputField
          label="画质"
          value={params.output_sizes ? "分别设置" : allowed.includes(params.resolution || "4K") ? params.resolution || "4K" : allowed.at(-1) || "4K"}
          options={allowed.length ? [...allowed, "分别设置"] : options.resolutions}
          onChange={(resolution) => onParams(resolution === "分别设置" ? {output_sizes: {}} : { resolution, output_sizes: undefined })}
        />
      </div>

      {modelTargets.length > 0 && <div className="space-y-1.5 rounded-xl bg-muted/60 p-2.5 text-[11.5px]">
        <div className="font-semibold">预计生成 {modelTargets.length} 张 · 各模型分别计费</div>
        {modelTargets.map(key => <div key={key} className="flex items-center justify-between">
          <span>{names[key]}</span>
          {unavailable(key) ? <button type="button" onClick={() => toggleModel(key)}>不可用 · 移除</button>
            : params.output_sizes && sizes(key).length > 1 ?
            <select aria-label={names[key] + " 画质"} className="rounded-md border bg-card px-2 py-1"
              value={outputSize(key, params)} onChange={e => onParams({output_sizes: {...params.output_sizes, [key]: e.target.value}})}>
              {sizes(key).map(size => <option key={size}>{size}</option>)}
            </select> : <span>{outputSize(key,params)}</span>}
        </div>)}
      </div>}
      {!hideSD && modelTargets.includes("sd35") && (
        <div className="overflow-hidden rounded-xl border border-border bg-panel">
          <button
            type="button"
            onClick={() => setSdOpen((open) => !open)}
            className="flex w-full items-center justify-between px-[13px] py-[11px] text-left"
          >
            <span className="text-[12.5px] font-bold text-secondary-foreground">SD 3.5 高级参数</span>
            <ChevronDown size={15} className={cn("text-muted-foreground transition-transform", sdOpen && "rotate-180")} />
          </button>
          {sdOpen && (
            <div className="grid grid-cols-2 gap-[11px] border-t border-border p-[13px]">
              <label className="flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">Seed（留空为随机）</span>
                <Input type="number" min={0} value={sdOptions.seed ?? ""} onChange={(e) => onSDOptions({ seed: e.target.value === "" ? null : Math.max(0, Number(e.target.value)) })} className="h-10 rounded-[10px] bg-card" />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">采样步数（10–50）</span>
                <Input type="number" min={10} max={50} value={sdOptions.steps} onChange={(e) => onSDOptions({ steps: Number(e.target.value) })} className="h-10 rounded-[10px] bg-card" />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">CFG（1–10）</span>
                <Input type="number" min={1} max={10} step={0.1} value={sdOptions.guidance_scale} onChange={(e) => onSDOptions({ guidance_scale: Number(e.target.value) })} className="h-10 rounded-[10px] bg-card" />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">地板参考强度（0.1–1）</span>
                <Input type="number" min={0.1} max={1} step={0.05} value={sdOptions.reference_strength} onChange={(e) => onSDOptions({ reference_strength: Number(e.target.value) })} className="h-10 rounded-[10px] bg-card" />
              </label>
              <label className="col-span-2 flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">正向追加</span>
                <Textarea rows={2} value={sdOptions.positive_addition} onChange={(e) => onSDOptions({ positive_addition: e.target.value })} className="rounded-[9px] bg-card" />
              </label>
              <label className="col-span-2 flex flex-col gap-1.5">
                <span className="text-[11.5px] font-semibold text-muted-foreground">负向追加</span>
                <Textarea rows={2} value={sdOptions.negative_addition} onChange={(e) => onSDOptions({ negative_addition: e.target.value })} className="rounded-[9px] bg-card" />
              </label>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
