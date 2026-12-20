// Start only on arrival. The map and reading notes can obscure the hint
// without restarting its clock when the reader returns.
export function showWalkHint(label,reduced){
  label.hidden=false;
  const finish=()=>{label.hidden=true};
  if(reduced || !label.animate){
    setTimeout(finish,6000);
    return;
  }
  label.animate([
    {opacity:0},{opacity:1,offset:.08},
    {opacity:1,offset:.88},{opacity:0}
  ],7500).finished.then(finish,finish);
}

// Play once after the first frame. Travel, switching views and closing
// a reading note never reset the lifetime of the opening lettering.
export function showInscription(label,reduced){
  label.hidden=false;
  const hold=3600;
  const finish=()=>{label.hidden=true};
  if(typeof label.animate!=='function'){
    setTimeout(finish,hold);
    return;
  }
  if(reduced){
    label.animate([{opacity:1},{opacity:0}],{delay:hold,duration:650,fill:'forwards'}).onfinish=finish;
    return;
  }
  const animations=[];
  for(const [column,line] of [...label.children].entries()){
    const letters=[...line.textContent];
    line.setAttribute('aria-label',line.textContent);
    line.replaceChildren();
    for(const [i,char] of letters.entries()){
      if(char==='　'){line.append(char);continue}
      const glyph=document.createElement('span');
      glyph.textContent=char;
      line.append(glyph);
      const y=letters.length>1?2*i/(letters.length-1)-1:0;
      const side=column===0?1:-1;
      const x=side*(11+(i*7)%10);
      const dy=y*21+Math.sin(i*3.8)*5;
      const delay=hold+(1-Math.abs(y))*260+column*85;
      animations.push(glyph.animate([
        {opacity:1,transform:'none',filter:'blur(0)'},
        {opacity:0,transform:`translate(${x}px,${dy}px) rotate(${side*y*7}deg)`,filter:'blur(3px)'}
      ],{duration:1550,delay,easing:'ease-in-out',fill:'forwards'}).finished);
    }
  }
  Promise.allSettled(animations).then(finish);
}
