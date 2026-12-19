import * as T from 'three';

// Ink sits on the Blender plaque, so the gilded rim and lettering fold together.
export function attachSigns(root) {
  if (typeof document === 'undefined') return;
  const sockets = [];
  root.traverse(n => {
    if (n.userData.inscription && !n.children.length) sockets.push(n);
  });
  for (const socket of sockets) {
    const {inscription,width,height,ink} = socket.userData;
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil(width*512);
    canvas.height = Math.ceil(height*512);
    const ctx = canvas.getContext('2d');
    const horizontal = width > height;
    const letters = [...inscription];
    if (horizontal) letters.reverse();
    const dx = canvas.width/(horizontal ? letters.length : 1);
    const dy = canvas.height/(horizontal ? 1 : letters.length);
    ctx.font = '700 '+Math.floor(.91*Math.min(dx,dy))+'px "Kaiti SC","KaiTi","Songti SC",serif';
    ctx.fillStyle = '#'+ink;
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center';
    letters.forEach((ch,i) => ctx.fillText(ch,dx*(horizontal?i+.5:.5),dy*(horizontal ? .53 : i+.53)));
    const map = new T.CanvasTexture(canvas);
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = 4;
    const text = new T.Mesh(new T.PlaneGeometry(width,height),new T.MeshBasicMaterial({
      map,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2,
    }));
    text.name = inscription;
    socket.add(text);
  }
}
