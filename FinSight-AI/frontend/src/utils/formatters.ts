export const fmt = (v:number|null|undefined, digits=2) => v==null||!Number.isFinite(v)?'—':v.toLocaleString(undefined,{maximumFractionDigits:digits})
export const compact = (v:number|null|undefined) => v==null?'—':Intl.NumberFormat(undefined,{notation:'compact',maximumFractionDigits:2}).format(v)
export const pct = (v:number|null|undefined) => v==null?'—':fmt(v)+'%'
export const tone = (v:number|null|undefined) => v==null?'muted':v>=0?'positive':'negative'
