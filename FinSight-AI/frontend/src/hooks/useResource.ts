import { useEffect, useState } from 'react'
import { request } from '../services/client'

type State<T> = {data: T | null; error: string; loading: boolean}
export function useResource<T>(path: string | null, revision = 0) {
  const [state, setState] = useState<State<T> & {key:string}>({data:null,error:'',loading:false,key:''})
  const key = (path || '') + ':' + revision
  useEffect(() => {
    if (!path) return
    const ctrl = new AbortController()
    request<T>(path,{signal:ctrl.signal}).then(data => {
      if (!ctrl.signal.aborted) setState({data,error:'',loading:false,key})
    }).catch((err:unknown) => {
      if (!ctrl.signal.aborted) setState({data:null,error:err instanceof Error?err.message:'Request failed',loading:false,key})
    })
    return () => ctrl.abort()
  }, [path,key])
  return state.key===key ? state : {data:null,error:'',loading:!!path}
}
