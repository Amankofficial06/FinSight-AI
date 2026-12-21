import {useState,type FormEvent} from 'react'
import {Heading,Section,Status} from '../components/common/UI'
import {Gate} from './Workspace'
import {useResource} from '../hooks/useResource'
import {post,remove} from '../services/client'
type Doc={id:number;title:string;characters:number}
type Answer={answer:string;mode:string;sources:{label:string;text:string}[]}
function Research(){
  const [rev,setRev]=useState(0),[title,setTitle]=useState(''),[body,setBody]=useState(''),[question,setQuestion]=useState(''),[symbol,setSymbol]=useState(''),[gemini,setGemini]=useState(false),[error,setError]=useState(''),[docError,setDocError]=useState(''),[busy,setBusy]=useState(false),[saving,setSaving]=useState(false)
  const [answers,setAnswers]=useState<{question:string;response:Answer}[]>([])
  const docs=useResource<Doc[]>('/api/documents',rev)
  const status=useResource<{gemini_configured:boolean}>('/api/assistant/status')
  async function add(e:FormEvent){e.preventDefault();setSaving(true);setDocError('');try{await post('/api/documents',{title,body});setTitle('');setBody('');setRev(x=>x+1)}catch(err){setDocError(err instanceof Error?err.message:'Save failed')}finally{setSaving(false)}}
  async function uploadPdf(file:File){
    if(file.size>2_000_000){setDocError('PDF must be under 2 MB');return}
    setSaving(true);setDocError('')
    try{
      const bytes=new Uint8Array(await file.arrayBuffer())
      let binary=''
      for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192))
      await post('/api/documents/pdf',{title:file.name.slice(0,150),content_base64:btoa(binary)})
      setRev(x=>x+1)
    }catch(err){setDocError(err instanceof Error?err.message:'PDF upload failed')}finally{setSaving(false)}
  }
  async function del(id:number){try{await remove('/api/documents/'+id);setRev(x=>x+1)}catch(err){setDocError(err instanceof Error?err.message:'Delete failed')}}
  async function ask(e:FormEvent){e.preventDefault();setBusy(true);setError('');try{const response=await post<Answer>('/api/assistant',{question,symbol:symbol.trim()||null,use_gemini:gemini});setAnswers(a=>[{question,response},...a]);setQuestion('')}catch(err){setError(err instanceof Error?err.message:'Request failed')}finally{setBusy(false)}}
  return <><Section title="Research assistant" action={<button className="secondary" onClick={()=>setAnswers([])}>Clear conversation</button>}>
    <form className="stack-form" onSubmit={ask}><label>Question<textarea required minLength={3} maxLength={2000} rows={3} placeholder="What does the uploaded report say about revenue growth?" value={question} onChange={e=>setQuestion(e.target.value)}/></label><div className="form-row"><label>Optional stock symbol<input value={symbol} onChange={e=>setSymbol(e.target.value)} maxLength={30} placeholder="AAPL"/></label><label className="check"><input type="checkbox" checked={gemini} disabled={!status.data?.gemini_configured} onChange={e=>setGemini(e.target.checked)}/> Use Gemini (sends retrieved excerpts to Google)</label><button className="primary" disabled={busy}>{busy?'Researching…':'Ask question'}</button></div></form><p className="source">{status.data?.gemini_configured?'Gemini available (opt in per request).':'Local retrieval mode · Configure Gemini in backend .env for generated answers.'}</p><Status error={error}/>
    <div className="conversation">{answers.map((a,i)=><article key={i}><div className="user-message">{a.question}</div><div className="assistant-message"><small>{a.response.mode}</small><p>{a.response.answer}</p>{a.response.sources.length>0&&<details><summary>Retrieved sources ({a.response.sources.length})</summary>{a.response.sources.map((s,j)=><div className="citation" key={j}><b>{s.label}</b><p>{s.text}</p></div>)}</details>}</div></article>)}</div>
  </Section><Section title="Research documents"><form className="stack-form" onSubmit={add}><label>Document title<input required maxLength={150} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>Research text<textarea required minLength={20} maxLength={100000} rows={5} value={body} onChange={e=>setBody(e.target.value)} placeholder="Paste a company filing or research report excerpt"/></label><label className="secondary file-label">Load .txt or .md<input type="file" accept=".txt,.md,text/plain" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;if(f.size>400000){setDocError('File too large');return}const t=await f.text();if(t.length>100000){setDocError('Maximum 100,000 characters');return}setBody(t);setTitle(f.name.slice(0,150));setDocError('')}}/></label><label className="secondary file-label">Import text-based PDF<input type="file" accept="application/pdf,.pdf" disabled={saving} onChange={e=>{const f=e.target.files?.[0];if(f)void uploadPdf(f)}}/></label><button className="primary" disabled={saving}>Save document</button></form><Status loading={docs.loading} error={docError||docs.error}/><div className="document-list">{docs.data?.map(d=><div key={d.id}><div><b>{d.title}</b><small>{d.characters.toLocaleString()} characters</small></div><button className="secondary" onClick={()=>del(d.id)}>Delete</button></div>)}</div><p className="source">Documents remain in your local database. Only retrieved excerpts are shared when you explicitly enable Gemini.</p></Section></>
}
export default function Assistant(){return <div className="page-stack"><Heading title="AI research assistant" description="Search your own financial research and latest available quote evidence."/><Gate><Research/></Gate></div>}
