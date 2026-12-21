import {useState,useEffect} from 'react'
import {tokenKey} from '../services/client'
export function useSession(){
  const [token,setToken]=useState(localStorage.getItem(tokenKey))
  useEffect(()=>{const listener=()=>setToken(localStorage.getItem(tokenKey));window.addEventListener('finsight-auth',listener);return()=>window.removeEventListener('finsight-auth',listener)},[])
  return token
}
