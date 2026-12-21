import {useState,type FormEvent} from 'react'
import {Link} from 'react-router-dom'
import {Heading,Section,Status,Source} from '../components/common/UI'
import {fmt,pct,tone,compact} from '../utils/formatters'
import FinancialChart,{type Point} from '../components/charts/FinancialChart'
import {useResource} from '../hooks/useResource'
import {enc} from '../services/client'
import type {StockQuoteResponse} from '../types/market'
type CompareData={symbols:string[];errors:Record<string,string>;points:Point[]}
type ScreenData={rows:StockQuoteResponse[];unavailable:string[]}
const palette=['#31d6a0','#93a8ff','#f1b964','#f0809a','#64c9f0','#b3a2e5','#e8d1a3','#72b897']
export default function Compare(){
  const [symbols,setSymbols]=useState('AAPL,MSFT,TSLA')
  const [period,setPeriod]=useState('6mo')
  const [run,setRun]=useState({symbols,period})
  const [minChange,setMinChange]=useState('')
  const comp=useResource<CompareData>('/api/analytics/compare?symbols='+enc(run.symbols)+'&period='+run.period)
  const screen=useResource<ScreenData>('/api/analytics/screener?symbols='+enc(run.symbols))
  function submit(e:FormEvent){e.preventDefault();setRun({symbols,period})}
  const rows=(screen.data?.rows||[]).filter(q=>minChange===''||(q.change_percent!=null&&q.change_percent>=Number(minChange))).sort((a,b)=>(b.change_percent??-Infinity)-(a.change_percent??-Infinity))
  return <div className="page-stack"><Heading title="Compare & screen" description="Compare normalized performance and filter a selected stock universe."/>
    <Section title="Select instruments"><form className="form-row" onSubmit={submit}><label>Symbols (up to 8, comma-separated)<input value={symbols} required maxLength={250} onChange={e=>setSymbols(e.target.value)}/></label><label>Period<select value={period} onChange={e=>setPeriod(e.target.value)}>{['1mo','3mo','6mo','1y','2y'].map(p=><option key={p}>{p}</option>)}</select></label><button className="primary">Compare</button></form></Section>
    <Section title="Relative performance (start = 100)"><Status loading={comp.loading} error={comp.error}/>{comp.data&&<><FinancialChart points={comp.data.points} series={comp.data.symbols.map((s,i)=>({key:s,label:s,color:palette[i]}))}/>{Object.entries(comp.data.errors).map(([s,e])=><p className="source" key={s}>{s}: {e}</p>)}<Source asOf={comp.data.points.at(-1)?.date}/><p className="source">Only common trading dates; no currency conversion or dividend adjustment.</p></>}</Section>
    <Section title="Quote screener" action={<label>Minimum change %<input type="number" step="any" value={minChange} onChange={e=>setMinChange(e.target.value)}/></label>}><Status loading={screen.loading} error={screen.error} empty={!!screen.data&&!rows.length}/>{screen.data&&<><div className="table-scroll"><table><thead><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Market cap</th><th>Volume</th><th>As of</th></tr></thead><tbody>{rows.map(q=><tr key={q.symbol}><td><Link to={'/stocks?symbol='+enc(q.symbol)}>{q.symbol}</Link><small>{q.name}</small></td><td>{q.currency||''} {fmt(q.current_price)}</td><td className={tone(q.change_percent)}>{pct(q.change_percent)}</td><td>{compact(q.market_cap)}</td><td>{compact(q.volume)}</td><td>{q.market_time?.slice(0,10)||'—'}</td></tr>)}</tbody></table></div><p className="source">{screen.data.unavailable.length?'Unavailable: '+screen.data.unavailable.join(', '):'All selected symbols returned quotes.'}</p><Source/></>}</Section>
  </div>
}
