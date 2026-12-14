import * as T from 'three';

// Keep play in a clear middle band, with shallow focus at the frame edges.
export function createLens(renderer) {
  const target = new T.WebGLRenderTarget(1, 1, {
    samples: Math.min(2, renderer.capabilities.maxSamples)
  });
  const size = new T.Vector2();
  const camera = new T.OrthographicCamera(-1,1,1,-1,0,1);
  const quad = new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms: { view: {value: target.texture}, resolution: {value: size} },
    vertexShader: `
      varying vec2 vUv;
      void main() { vUv = uv; gl_Position = vec4(position.xy,0.,1.); }
    `,
    fragmentShader: `
      uniform sampler2D view;
      uniform vec2 resolution;
      varying vec2 vUv;
      void main() {
        float edge = smoothstep(.69,1.,vUv.y)+1.-smoothstep(0.,.17,vUv.y);
        vec2 radius = vec2(resolution.y*.004*edge)/resolution;
        vec3 c = texture2D(view,vUv).rgb;
        if(edge > .02) {
          for(int j=1;j<=12;j++){
            float i=float(j);
            vec2 ray=vec2(cos(i*2.4),sin(i*2.4));
            c+=texture2D(view,vUv+ray*sqrt(i/12.)*radius).rgb;
          }
          c/=13.;
        }
        vec2 q = vUv-.5;
        gl_FragColor = vec4(c*(1.04-.32*dot(q,q)),1.);
        #include <colorspace_fragment>
      }
    `,
  }));
  return (scene,viewCamera) => {
    renderer.getDrawingBufferSize(size);
    target.setSize(size.x,size.y);
    renderer.setRenderTarget(target);
    renderer.render(scene,viewCamera);
    renderer.setRenderTarget(null);
    renderer.render(quad,camera);
  };
}
