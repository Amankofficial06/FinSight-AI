import {useEffect,useRef,useState} from 'react'
import type {HistoricalPrice} from '../../types/market'
import {fmt} from '../../utils/formatters'

export type Point = {date:string;[key:string]:string|number|null}
export type Series = {key:string;label:string;color:string}

export default function FinancialChart({points,series,candles=false,volume=false,height=330}:{
  points:Point[]|HistoricalPrice[];series:Series[];candles?:boolean;volume?:boolean;height?:number
}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  const [width,setWidth]=useState(700)
  const [hover,setHover]=useState<number|null>(null)
  useEffect(()=>{
    const el=canvas.current
    if (!el) return
    const obs=new ResizeObserver(([entry])=>setWidth(Math.max(200,Math.floor(entry.contentRect.width))))
    obs.observe(el)
    return ()=>obs.disconnect()
  },[])
  useEffect(()=>{
    const el=canvas.current;if(!el||!points.length)return
    const ratio=window.devicePixelRatio||1
    el.width=width*ratio;el.height=height*ratio
    const ctx=el.getContext('2d');if(!ctx)return
    ctx.scale(ratio,ratio);ctx.clearRect(0,0,width,height)
    const left=12,right=width-68,top=20,bottom=height-(volume?77:35)
    const range: number[]=[]
    points.forEach(p=>{
      const row=p as Point
      const keys=candles?['high','low',...series.filter(s=>s.key!=='close').map(s=>s.key)]:series.map(s=>s.key)
      keys.forEach(k=>{const v=row[k];if(typeof v==='number'&&Number.isFinite(v))range.push(v)})
    })
    if(!range.length)return
    const min=Math.min(...range),max=Math.max(...range)
    const spread=max-min||Math.max(Math.abs(max)*.02,1)
    const low=min-spread*.06,high=max+spread*.06
    const x=(i:number)=> left+(right-left)*(i+.5)/points.length
    const y=(v:number)=>top+(high-v)/(high-low)*(bottom-top)
    ctx.font='11px system-ui';ctx.textBaseline='middle'
    for(let i=0;i<=4;i++){
      const v=high-i*(high-low)/4
      ctx.strokeStyle='#243449';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(left,y(v));ctx.lineTo(right,y(v));ctx.stroke()
      ctx.fillStyle='#91a3ba';ctx.fillText(fmt(v),right+7,y(v))
    }
    const barWidth=Math.max(1,Math.min(12,(right-left)/points.length*.7))
    const maxVol=Math.max(1,...points.map(p=>Number((p as Point).volume)||0))
    points.forEach((p,i)=>{
      const r=p as Point
      if(candles&&typeof r.open==='number'&&typeof r.close==='number'&&typeof r.low==='number'&&typeof r.high==='number'){
        const color=r.close>=r.open?'#31d6a0':'#f07183'
        ctx.strokeStyle=color;ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(x(i),y(r.high));ctx.lineTo(x(i),y(r.low));ctx.stroke()
        ctx.fillRect(x(i)-barWidth/2,Math.min(y(r.open),y(r.close)),barWidth,Math.max(1,Math.abs(y(r.open)-y(r.close))))
      }
      if(volume&&typeof r.volume==='number'){
        const vh=r.volume/maxVol*35
        ctx.fillStyle='#365d59';ctx.fillRect(x(i)-barWidth/2,bottom+45-vh,barWidth,vh)
      }
    })
    for(const s of series){
      if(candles&&s.key==='close')continue
      ctx.strokeStyle=s.color;ctx.lineWidth=1.8;ctx.beginPath();let started=false
      points.forEach((p,i)=>{
        const v=(p as Point)[s.key]
        if(typeof v!=='number'||!Number.isFinite(v)){started=false;return}
        if(!started){ctx.moveTo(x(i),y(v));started=true}else ctx.lineTo(x(i),y(v))
      });ctx.stroke()
    }
    ctx.fillStyle='#91a3ba';ctx.textAlign='center'
    const tickCount=Math.min(width<430?3:5,points.length)
    for(let i=0;i<tickCount;i++){
      const idx=Math.round(i*(points.length-1)/Math.max(1,tickCount-1))
      ctx.fillText(points[idx].date.slice(5),Math.max(32,Math.min(right-20,x(idx))),height-13)
    }
    ctx.textAlign='left'
    if(hover!==null&&hover<points.length){
      ctx.strokeStyle='#7890a8';ctx.setLineDash([4,4]);ctx.beginPath();ctx.moveTo(x(hover),top);ctx.lineTo(x(hover),bottom);ctx.stroke();ctx.setLineDash([])
    }
  },[points,series,candles,volume,width,height,hover])
  const selected=points[hover??points.length-1] as Point|undefined
  if(!points.length)return <p className="status">No chart data.</p>
  return <div className="chart-wrap">
    <div className="chart-tooltip"><span>{selected?.date}</span>{(candles?['open','high','low','close']:series.map(s=>s.key)).map(k=><span key={k}>{k.toUpperCase()} <b>{fmt(typeof selected?.[k]==='number'?selected[k]:null)}</b></span>)}</div>
    <canvas ref={canvas} style={{width:'100%',height}} aria-label="Historical financial chart" role="img" onMouseMove={e=>{const rect=e.currentTarget.getBoundingClientRect();setHover(Math.max(0,Math.min(points.length-1,Math.floor((e.clientX-rect.left-12)/(width-80)*points.length))))}} onMouseLeave={()=>setHover(null)}/>
    <div className="legend">{series.map(s=><span key={s.key}><i style={{background:s.color}}/>{s.label}</span>)}{volume&&<span>Volume below price</span>}</div>
  </div>
}
