// The zinc roof drains outwards. Two glazed bays admit daylight above the platform benches.
const eave = 2.56, ridge = -2.11, reach = 1.38
const frame = '#63776e', zinc = '#7c8981', putty = '#a6aba0'
const surface = (x, t, side, lift = 0) => [x, eave + .39 * t + lift, ridge + side * reach * (1 - t)]

function pane(m, left, right, low, high, side, lift, colour, finish) {
  const points = [surface(left, low, side, lift), surface(right, low, side, lift),
    surface(right, high, side, lift), surface(left, high, side, lift)]
  if (side < 0) points.reverse()
  m.quad(...points, colour, finish, points.map(([x, , z]) => [x, z]))
}

function gutter(m, side) {
  // Folded sheet with an open channel and a beaded outer lip. The run falls towards its outlet.
  const edge = ridge + side * reach, outline = [[-.014,.005],[.003,-.060],[.041,-.087],[.091,-.082],[.126,-.041],[.121,-.009],[.106,-.006]]
  const profile = (x, [off, height]) => [x, eave + height - (x+7) * .003, edge + off * side]
  for (let i = 1; i < outline.length; i++) {
    const a = outline[i-1], b = outline[i]
    const face = [profile(-7.04,a), profile(7.04,a), profile(7.04,b), profile(-7.04,b)]
    if (side > 0) face.reverse()
    m.quad(...face, zinc, 'zinc')
  }
  for (const x of [-5.8,-1.95,1.95,5.8]) {
    const under = profile(x,[.08,-.101])
    m.beam(surface(x, .025, side, -.10), under, .035, .043, frame, 'iron')
  }
}

function roofLight(m, left, right, side) {
  const low = .19, high = .89, curb = .067
  const point = (x,t,h) => surface(x,t,side,h)
  for (const t of [low,high]) {
    const a=point(left,t,curb), b=point(right,t,curb)
    m.beam(a,b,.043,.056,frame,'iron')
    m.beam(point(left,t,.03),point(right,t,.03),.065,.055,zinc,'zinc')
  }
  for (const x of [left,right]) m.beam(point(x,low,curb),point(x,high,curb),.038,.052,frame,'iron')
  const split=.53
  pane(m,left,right,low,split,side,curb-.007,'#acbdb8','greenGlass')
  pane(m,left,right,split,high,side,curb-.004,'#bac4b9','greenGlass')
  // The high pane overlaps the lower pane; a narrow putty edge marks the joint.
  m.beam(point(left,split,curb),point(right,split,curb),.014,.023,putty,'zinc')
}

export function buildPlatformCanopy(m) {
  for (const side of [-1,1]) {
    for (let bay=0; bay<20; bay++) {
      const x=-7+bay*.7, next=-7+(bay+1)*.7
      const glazed=(bay>=3 && bay<=6) || (bay>=10 && bay<=13)
      if (glazed) {
        pane(m,x,next,0,.19,side,0,zinc,'zinc')
        pane(m,x,next,.89,1,side,0,zinc,'zinc')
        roofLight(m,x,next,side)
      } else pane(m,x,next,0,1,side,0,zinc,'zinc')
      if (!glazed || bay===3 || bay===10)
        m.beam(surface(x,0,side,.012),surface(x,1,side,.012),.026,.031,'#8b978d','zinc')
    }
    for (const x of [-5.8,-1.95,1.95,5.8]) {
      m.beam(surface(x,0,side,-.045),surface(x,1,side,-.045),.076,.084,frame,'iron')
      m.beam([x,eave-.49,ridge],surface(x,.28,side,-.075),.045,.045,frame,'iron')
    }
    m.beam(surface(-7, .52, side, -.077),surface(7,.52,side,-.077),.047,.062,frame,'iron')
    m.box(0,eave-.064,ridge+side*reach,14.1,.096,.067,frame,'iron')
    gutter(m,side)
  }
  m.rod([-7.06,eave+.413,ridge],[7.06,eave+.413,ridge],.038,zinc,'zinc',8)
  // The downpipe is on the street side, away from the train's swept path.
  const drain=[[5.80,2.47,-3.55],[5.80,2.25,-3.55],[5.8,2.09,-3.09],[5.8,.32,-3.09],[5.8,.12,-3.20]]
  for(let i=1;i<drain.length;i++) m.rod(drain[i-1],drain[i],.045,'#7c877d','zinc',8)
  for(const y of [.71,1.80]) m.box(5.80,y,-3.09,.116,.028,.095,frame,'iron')
}
