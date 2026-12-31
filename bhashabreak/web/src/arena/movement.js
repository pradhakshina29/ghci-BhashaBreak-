const reduce=matchMedia('(prefers-reduced-motion: reduce)')
function judges(){return Array.from(document.querySelectorAll('#actors>div'))}
let pendingDraw=0, transitionTimer=0
function positionActors(){
 pendingDraw=0
 const groups=[...document.querySelectorAll(document.body.classList.contains('home') ? '.stage .trio,.stage .deck' : '.pageHead .trio')]
 if(!groups.length||reduce.matches)return
 const home=document.body.classList.contains('home')
 const targets=groups.map(group=>[...group.querySelectorAll('.anchor, :scope > i')].map(el=>el.getBoundingClientRect()))
 const targetY=groups.map((group,index)=>index===0?0:group.closest('.chamber,.scoreScene').getBoundingClientRect().top+scrollY)
 const blend=(v)=>{v=Math.min(1,Math.max(0,v));return v*v*(3-2*v)}
 judges().forEach((actor,i)=>{
  const frame=targets.map((g,k)=>{
   const r=g[i]
   return [r.left+r.width/2,r.top+scrollY+r.height/2-targetY[k],r.width]
  })
  let [x,y,w]=frame[0]
  if(home){
   let k=scrollY<targetY[1]?0:1
   let f=blend((scrollY-targetY[k])/(targetY[k+1]-targetY[k]))
   
   ;[x,y,w]=frame[k].map((v,n)=>v+(frame[k+1][n]-v)*f)
   const arch=Math.sin(f*Math.PI)
   y+=Math.min(scrollY,targetY[2])-arch*(25+28*i)
   w*=1-arch*.5
   actor.style.opacity=String(1-arch*.68)
  }else actor.style.opacity='1'
  actor.style.transform='translate3d('+x+'px,'+y+'px,0) scale('+(w/300)+')'
 })
}
export function scheduleActors(){if(!pendingDraw)pendingDraw=requestAnimationFrame(positionActors)}
export function moveJudges(animate){
 const stage=document.querySelector('#actors')
 clearTimeout(transitionTimer)
 const offset=Number(stage.dataset.offset||0)
 if(animate&&!reduce.matches){
  judges().forEach(el=>{
   const rect=el.getBoundingClientRect()
   el.style.transition='none'
   const startY=rect.top+rect.height/2-offset
   const inFrame=startY>0&&startY<innerHeight
   el.style.transform='translate3d('+(rect.left+rect.width/2)+'px,'+(inFrame?startY:innerHeight*.6)+'px,0) scale('+(inFrame?rect.width/300:.2)+')'
   el.style.opacity=inFrame?'1':'0'
  })
  void stage.offsetWidth
  judges().forEach((el,i)=>el.style.transition='transform '+(780+i*80)+'ms cubic-bezier(.2,.78,.15,1),opacity .55s')
  transitionTimer=setTimeout(()=>judges().forEach(el=>el.style.transition=''),990)
 }else judges().forEach(el=>el.style.transition='')
 stage.dataset.offset=0
 positionActors()
}
addEventListener('scroll',()=>{document.querySelector('#actors').dataset.offset=scrollY;if(document.body.classList.contains('home'))scheduleActors()},{passive:true})
addEventListener('resize',scheduleActors)

let finish=()=>{}
export function intro(){
 const header=document.querySelector("header")
 finish()
 scrollTo(0,0)
 const overlay=document.createElement('div')
 overlay.id='intro'
 overlay.setAttribute('aria-hidden','true')
 overlay.innerHTML='<div class="curtain"></div><div class="curtain"></div><div id="word"><span>Bhasha</span><em>Break</em></div>'
 document.body.append(overlay)
 document.body.classList.add('playing')
 const word=overlay.querySelector('#word')
 const seam=word.lastChild.getBoundingClientRect().left
 const width=overlay.clientWidth
 const animations=[]
 let timer
 function play(el,frames,timing){
  const animation=el.animate(frames,{fill:'both',...timing})
  animations.push(animation)
  return animation
 }
 finish=()=>{
  clearTimeout(timer)
  animations.forEach(a=>{a.onfinish=null;a.cancel()})
  overlay.remove()
  document.body.classList.remove('playing')
  finish=()=>{}
 }
 overlay.onclick=finish
 overlay.onwheel=finish
 overlay.ontouchmove=finish
 const panels=overlay.querySelectorAll('.curtain')
 if(reduce.matches){timer=setTimeout(finish,750);return}
 // Measure the join in the actual rendered font, including on narrow screens.
 const height=overlay.clientHeight
 const spread=Math.min(width*.055,height*.085)
 const offsets=[.62,.15,.29,-.22,-.1,-.68,-.33,-.44,.02,-.1,.08,-.03,0,.05,-.09,.22,.06,.64,.38,.52,-.14,.08,-.39,-.24,-.82]
 const points=offsets.map((x,i)=>[seam+x*spread,height*i/(offsets.length-1)])
 const svgNS='http://www.w3.org/2000/svg'
 const travel={delay:1430,duration:1350,easing:'cubic-bezier(.64,.03,.2,1)'}
 play(word,[{opacity:0,transform:'scale(.9)'},{opacity:1,transform:'scale(1)'}],{duration:630,easing:'ease-out'})
 panels.forEach((panel,i)=>{
  const sign=i?1:-1
  const edge=points.map(([x,y])=>(x-sign*.65)+'px '+y+'px')
  const outer=i?'100%':'0%'
  panel.style.clipPath='polygon('+[outer+' 0%',...edge,outer+' 100%'].join(',')+')'
  const svg=document.createElementNS(svgNS,'svg')
  svg.setAttribute('width','100%')
  svg.setAttribute('height','100%')
  svg.setAttribute('class','fracture')
  panel.append(svg)
  function trace(line,delay,duration,weight){
   const path=document.createElementNS(svgNS,'path')
   path.setAttribute('d','M'+line.map(p=>p.join(' ')).join(' L'))
   path.setAttribute('stroke-width',weight)
   path.setAttribute('pathLength','1')
   path.setAttribute('stroke-dasharray','1 1')
   svg.append(path)
   play(path,[{strokeDashoffset:'1'},{strokeDashoffset:'0'}],{delay,duration,easing:'linear'})
  }
  trace(points.slice(0,13).reverse(),825,505,3.3)
  trace(points.slice(12),825,505,3.3)
  for(const k of (i?[7,15,20]:[4,9,17])){
   const [x,y]=points[k],dir=k<12?-1:1
   trace([[x,y],[x+sign*spread*.55,y+dir*height*.021],[x+sign*spread*.49,y+dir*height*.033],[x+sign*spread*1.16,y+dir*height*.058]],825+Math.abs(k-12)*42,205,1.1)
  }
  const x=sign*((i?width-seam:seam)+spread+6)
  const frames=[{transform:'translateX(0)'},{transform:'translateX('+x+'px)'}]
  play(panel,frames,travel)
  play(word.children[i],frames,travel)
 })
 const zoom={delay:1440,duration:1500,easing:'cubic-bezier(.38,0,.16,1)'}
 const shift=seam-width/2
 play(document.querySelector('#actors'),[
  {transform:'translateX('+shift+'px) scale(.62)'},
  {transform:'translateX(0) scale(1)'}
 ],zoom)
 play(document.querySelector('.journey'),[{opacity:0},{opacity:1}],{delay:2330,duration:540})
 play(document.querySelector('.mast'),[{opacity:0,transform:'translateY(16px)'},{opacity:1,transform:'translateY(0)'}],{delay:2080,duration:650,easing:'ease-out'})
 play(header,[{opacity:0},{opacity:1}],{delay:2310,duration:650}).onfinish=finish
}

export function skip(){finish()}
window.addEventListener('resize',skip)
window.addEventListener('keydown',e=>{if(['Escape','Tab'].includes(e.key))skip()})
