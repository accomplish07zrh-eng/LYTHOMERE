// Window over the binder's folding room. Its floor and the lamp position also locate the light in the town survey.
export function bindingLamp(lot) {
  const eave=2.59+(lot.n-1)*1.99
  return [-lot.w*.065-.50,eave+.905,lot.d/2-.15]
}
export function foldingLoft(m, lot, sill, head, left, right, trim) {
  const centre=(left+right)*.5,w=right-left, z=sill[0], floor=sill[1],h=head[1]-floor
  m.at(centre,floor,z,0,a=>{
    const oak='#a4886c',ash='#d4c7aa',brass='#a99975'
    a.box(0,-.045,-.41,w,.095,.92,'#937d66','wood')
    a.box(0,h*.52,-.91,w,h+.09,.065,'#c5c6b5','plaster')
    for(const s of [-1,1]){
      a.box(s*(w/2-.032),h/2,-.40,.063,h,.87,ash,'wood')
      a.box(s*w*.34,.24,-.41,.049,.46,.18,oak,'wood')
    }
    a.box(0,.49,-.41,w-.15,.06,.47,'#baa488','wood')
    // Short drawers of letterpress sorts at the far end of the table.
    a.box(.66,.68,-.58,.57,.31,.24,oak,'wood')
    for(let row=0;row<3;row++)for(let col=0;col<2;col++){
      const x=.66+(col-.5)*.273,y=.583+row*.096
      a.box(x,y,-.448,.248,.08,.023,'#b9a182','wood');a.box(x,y,-.431,.068,.014,.015,brass,'brass')
    }
    // Nested folded signatures leave a narrow line of shadow between the paper and its covers.
    const sizes=[[.24,.24],[.27,.205],[.22,.19]]
    for(let i=0;i<sizes.length;i++)a.at(.13+i*.013,.55+i*.046,-.37+i*.011,(i-1)*.12,b=>{
      b.box(0,0,0,sizes[i][0],.035,sizes[i][1],'#e6dcc4','paper')
      b.box(0,.019,0,sizes[i][0]+.014,.008,sizes[i][1]+.01,['#728a86','#a57a64','#b3a479'][i],'cloth')
    })
    a.at(-.34,.524,-.34,-.22,b=>{
      b.quad([-.26,0,-.126],[-.045,.016,-.138],[-.045,.019,.125],[-.26,0,.12],'#ddd6bd','paper')
      b.quad([-.045,.016,-.138],[.19,0,-.11],[.18,0,.119],[-.045,.019,.125],'#f0e5ca','paper')
    })
    const [lx,ly,lz]=bindingLamp(lot), x=lx-centre,y=ly-floor,d=lz-z
    a.disk(x-.235,.537,d-.15,.108,.034,brass,'brass',14)
    a.rod([x-.235,.55,d-.15],[x-.19,y+.120,d-.095],.017,brass,'brass',7)
    a.rod([x-.19,y+.120,d-.095],[x,y+.123,d],.017,brass,'brass',7)
    a.lathe(x,y+.022,d,[[0,.150],[.035,.145],[.091,.078],[.105,.031]],'#64837b','paint',16)
    // The lower opal rim shows below the shade from the quay.
    a.lathe(x,y,d,[[-.056,0],[-.052,.076],[-.034,.127],[.012,.139],[.032,.137]],'#eedbc1','lit1',16)
    for(let i=0;i<=4;i++)a.box(-w/2+i*w/4,h*.5,.007,i===0||i===4?.074:.039,h+.022,.073,trim,'outsidewood')
    for(const y0 of [.019,h*.74,h-.019])a.box(0,y0,.015,w+.06,.04,.074,trim,'outsidewood')
    for(let k=0;k<4;k++){
      const l=-w/2+k*w/4+.024,r=l+w/4-.050,zg=.002
      a.quad([l,.033,zg],[r,.033,zg],[r,h-.036,zg],[l,h-.036,zg],'#cad9d2','greenGlass',[[0,0],[1,0],[1,1],[0,1]])
    }
    // The far lath blind shades the paper stock while the lamp side faces the river.
    for(let i=0;i<4;i++)a.at(w*.375,h-.07-i*.060,-.043,0,b=>b.box(0,0,0,w*.244,.016,.071,'#b8a58a','wood'),-.28)
    a.box(0,-.071,.044,w+.19,.07,.16,'#bdbaa8','stone')
  })
}
