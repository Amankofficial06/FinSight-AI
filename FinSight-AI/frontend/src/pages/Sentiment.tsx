import {useState} from 'react'
import {useSearchParams} from 'react-router-dom'
import {Heading,Section,Status,Metric,SymbolForm,Source} from '../components/common/UI'
import {useResource} from '../hooks/useResource'
import {enc} from '../services/client'
type Article={title:string;url:string|null;publisher:string|null;published_at:string|null;sentiment:'positive'|'negative'|'neutral'}
type News={symbol:string;source:string;method:string;articles:Article[];counts:Record<string,number>}
export default function Sentiment(){
  const [params]=useSearchParams()
  const [symbol,setSymbol]=useState(params.get('symbol')||'AAPL')
  const [filter,setFilter]=useState('all')
  const [model,setModel]=useState('lexicon')
  const result=useResource<News>('/api/news/'+enc(symbol)+'?model='+model)
  const data=result.data
  return <div className="page-stack"><Heading title="News sentiment" description="Review provider headlines and a transparent headline-keyword sentiment score."/>
    <Section title="News search"><SymbolForm initial={symbol} onSubmit={setSymbol} button="Fetch headlines"><label>Model<select value={model} onChange={e=>setModel(e.target.value)}><option value="lexicon">Keyword heuristic</option><option value="finbert">FinBERT (optional install)</option></select></label></SymbolForm></Section>
    <Status loading={result.loading} error={result.error}/>{data&&<><div className="metrics-grid"><Metric label="Positive" value={data.counts.positive} colour="positive"/><Metric label="Neutral" value={data.counts.neutral}/><Metric label="Negative" value={data.counts.negative} colour="negative"/></div>
    <Section title={symbol+' · Headlines'} action={<select aria-label="Filter sentiment" value={filter} onChange={e=>setFilter(e.target.value)}>{['all','positive','neutral','negative'].map(x=><option key={x}>{x}</option>)}</select>}>
      {!data.articles.filter(a=>filter==='all'||a.sentiment===filter).length&&<Status empty/>}
      <div className="news-list">{data.articles.filter(a=>filter==='all'||a.sentiment===filter).map((article,i)=><article key={i}><div><span className={'sentiment '+article.sentiment}>{article.sentiment}</span><small>{article.publisher||'Unknown publisher'} · {article.published_at?.slice(0,10)||'Date unavailable'}</small></div>{article.url?<a href={article.url} target="_blank" rel="noreferrer">{article.title} ↗</a>:<strong>{article.title}</strong>}</article>)}</div><Source/><p className="source">{data.method}. Headlines alone are insufficient to assess investment prospects.</p></Section></>}
  </div>
}
