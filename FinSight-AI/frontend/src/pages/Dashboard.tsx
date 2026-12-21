import {Link} from 'react-router-dom'
import {ArrowUpRight,ChartCandlestick,Brain,Bot,Wallet} from 'lucide-react'
import {useState} from 'react'
import {Heading,Section,Status,Metric,Source} from '../components/common/UI'
import {fmt,pct,tone} from '../utils/formatters'
import {useResource} from '../hooks/useResource'
import FinancialChart from '../components/charts/FinancialChart'
import {enc} from '../services/client'
import type {StockQuoteResponse,HistoricalDataResponse} from '../types/market'
const markets=[['S&P 500','^GSPC'],['NASDAQ Composite','^IXIC'],['NIFTY 50','^NSEI'],['SENSEX','^BSESN']]
function IndexCard({name,symbol,onSelect,active}:{name:string;symbol:string;onSelect:()=>void;active:boolean}){
  const q=useResource<StockQuoteResponse>('/api/market/quote/'+enc(symbol))
  return <button className={'index-card '+(active?'active-index':'')} onClick={onSelect}><div className="index-top"><span>{name}</span><ArrowUpRight size={15}/></div><small>{symbol}</small>{q.data?<><strong>{fmt(q.data.current_price)}</strong><span className={tone(q.data.change_percent)}>{pct(q.data.change_percent)}</span><small>{q.data.market_time?.slice(0,10)||'Timestamp unavailable'}</small></>:<Status loading={q.loading} error={q.error}/>}</button>
}
export default function Dashboard(){
  const [symbol,setSymbol]=useState('^NSEI')
  const [period,setPeriod]=useState('3mo')
  const history=useResource<HistoricalDataResponse>('/api/market/history/'+enc(symbol)+'?period='+period)
  const data=history.data?.data||[]
  const change=data.length>1?(data.at(-1)!.close/data[0].close-1)*100:null
  return <div className="page-stack">
    <Heading title="Market overview" description="Track global indices and research financial markets in one workspace."/>
    <div className="index-grid">{markets.map(([name,s])=><IndexCard key={s} name={name} symbol={s} active={symbol===s} onSelect={()=>setSymbol(s)}/>)}</div>
    <Section title={markets.find(m=>m[1]===symbol)?.[0]||symbol} action={<div className="segmented">{['1mo','3mo','6mo','1y'].map(p=><button key={p} className={p===period?'selected':''} onClick={()=>setPeriod(p)}>{p.toUpperCase()}</button>)}</div>}>
      <Status loading={history.loading} error={history.error}/>{data.length>0&&<><div className="metrics-grid"><Metric label="Latest close" value={fmt(data.at(-1)?.close)}/><Metric label="Period return" value={pct(change)} colour={tone(change)}/><Metric label="Sessions" value={data.length}/></div><FinancialChart points={data} series={[{key:'close',label:'Index close',color:'#31d6a0'}]}/></>}<Source asOf={data.at(-1)?.date}/>
    </Section>
    <div className="feature-grid">{[
      {title:'Stock analysis',description:'Charts, company fundamentals and technical signals.',icon:ChartCandlestick,to:'/stocks'},
      {title:'Forecast lab',description:'Compare ML forecasts against a persistence baseline.',icon:Brain,to:'/predictions'},
      {title:'Research assistant',description:'Ask questions using stock quotes and your documents.',icon:Bot,to:'/assistant'},
      {title:'My portfolio',description:'Track holdings and currency-separated valuations.',icon:Wallet,to:'/portfolio'}
    ].map(f=><Link className="feature" to={f.to} key={f.to}><f.icon size={24}/><strong>{f.title}</strong><p>{f.description}</p><span>Open workspace <ArrowUpRight size={14}/></span></Link>)}</div>
  </div>
}
