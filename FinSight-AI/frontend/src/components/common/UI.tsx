import type { ReactNode, FormEvent } from 'react'
import { useState } from 'react'
export function Section({title,children,action}:{title:string;children:ReactNode;action?:ReactNode}) {
  return <section className="panel"><div className="section-head"><h2>{title}</h2>{action}</div>{children}</section>
}
export function Heading({title,description}:{title:string;description:string}) {
  return <div className="page-heading"><h1>{title}</h1><p>{description}</p></div>
}
export function Status({loading,error,empty=false}:{loading?:boolean;error?:string;empty?:boolean}) {
  return error ? <div role="alert" className="status error">{error}</div> : loading ? <div role="status" className="status">Loading data…</div> : empty ? <div className="status">No data available.</div> : null
}
export function Metric({label,value,sub,colour}:{label:string;value:ReactNode;sub?:ReactNode;colour?:string}) {
  return <div className="metric"><span>{label}</span><strong className={colour||''}>{value}</strong>{sub&&<small>{sub}</small>}</div>
}
export function SymbolForm({onSubmit,initial='AAPL',children,button='Analyze'}:{onSubmit:(s:string)=>void;initial?:string;children?:ReactNode;button?:string}) {
  const [symbol,setSymbol]=useState(initial)
  function submit(e:FormEvent){e.preventDefault();onSubmit(symbol.trim().toUpperCase())}
  return <form className="form-row" onSubmit={submit}><label>Stock symbol<input value={symbol} onChange={e=>setSymbol(e.target.value)} required maxLength={30} placeholder="RELIANCE.NS" /></label>{children}<button className="primary" type="submit">{button}</button></form>
}
export function Source({source='Yahoo Finance',asOf}:{source?:string;asOf?:string|null}) {
  return <p className="source">Source: {source} · {asOf?'As of '+asOf:'Latest available data'} · May be delayed</p>
}
