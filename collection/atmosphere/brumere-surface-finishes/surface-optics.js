import { fieldUV, fieldSizeGLSL } from '#brumere/scene/world-domain.js'
import { crossings, railY, railZ, tangent } from '#brumere/scene/geography.js'

const stationX = 14
const stationAngle = tangent(railZ, stationX)

const snowTraffic = `
float snowSegment(vec2 p, vec2 a, vec2 b) {
  vec2 span=b-a;
  return length(p-a-span*clamp(dot(p-a,span)/dot(span,span),0.,1.));
}
// The pavilion paths use world-space paving UVs. These are their centre lines in courtyards.js.
float pavilionWalk(vec2 p) {
  vec2 a=vec2(21.1,-12.08), b=vec2(21.25,-14.6), c=vec2(20.66,-17.2);
  vec2 d=vec2(21.06,-20.1), e=vec2(21.97,-22.6), f=vec2(23.1,-24.7);
  float north=min(min(snowSegment(p,a,b),snowSegment(p,b,c)),snowSegment(p,c,d));
  north=min(north,min(snowSegment(p,d,e),snowSegment(p,e,f)));
  vec2 bend=vec2(22.07,-7.68);
  return min(north,min(snowSegment(p,vec2(21.45,-9.5),bend),snowSegment(p,bend,vec2(23.55,-5.66))));
}
float wheelWear(float across, float stagger) {
  float lane=abs(across+stagger);
  float wheel=1.-smoothstep(.09,.33,abs(lane-.59));
  return (.37+.58*wheel)*(1.-smoothstep(.85,1.30,lane));
}
vec2 stationAxes(vec2 p) {
  vec2 d=p-vec2(${stationX.toFixed(1)},${railZ(stationX).toFixed(5)});
  vec2 axis=vec2(${Math.cos(stationAngle).toFixed(6)},${(-Math.sin(stationAngle)).toFixed(6)});
  return vec2(dot(d,axis), dot(d,vec2(-axis.y,axis.x)));
}
float trafficWear(vec2 metres, float fleck, float lift, float pavement, vec2 station) {
  vec2 p=townPos.xz;
  float stagger=.16*fleck;
  float wear=.13*pavement*(1.-smoothstep(.25,.75,lift));
  if (snowRetention<.80) {
    wear=.33+.48*(1.-smoothstep(.10,.32,abs(metres.x-.32+stagger)));
    if (snowRetention<.70 || abs(metres.x-p.x)<.01) wear=wheelWear(metres.y,stagger);
    else if (abs(metres.y-p.y)<.01) {
      vec2 bridgeX=vec2(${crossings.join(', ')});
      if (abs(p.x-bridgeX.x)<2.8) wear=wheelWear(metres.x-1.34,stagger);
      else if (abs(p.x-bridgeX.y)<2.2) wear=.17+.76*(1.-smoothstep(.26,.83,abs(metres.x-.91+stagger)));
    }
  } else if (snowRetention<.90) {
    wear=.32+.12*pavement;
    if (lift<.32 && abs(metres.x-p.x)<.01 && abs(metres.y-p.y)>.01) {
      float rim=abs(metres.y)-(abs(metres.y)>1.75 ? 1.70 : 1.25);
      if (rim>.06 && rim<.49) wear=.10+.58*smoothstep(.06,.34,rim);
    }
    if (p.x>19. && p.x<25. && p.y> -26. && p.y< -4. && lift<.32)
      wear=max(wear,.26+.68*(1.-smoothstep(.14,.55,pavilionWalk(p)+stagger)));
  } else if (p.x>17. && p.x<25. && p.y< -34. && p.y> -44. && lift<1.8) {
    float flight=min(snowSegment(p,vec2(18.10,-35.53),vec2(18.23,-37.96)),snowSegment(p,vec2(23.38,-40.52),vec2(23.82,-43.17)));
    wear=.86*(1.-smoothstep(.13,.46,flight+stagger));
  }
  float treadY=${railY(stationX).toFixed(3)}+.29-max(0.,station.x-7.27)*(.195/.24);
  if (station.x> -7.3 && station.x<14.2 && abs(townPos.y-treadY)<.20) {
    if (station.x>7.12 && abs(station.y+2.1)<.57) wear=.16+.80*(1.-smoothstep(.15,.50,abs(station.y+2.1+stagger)));
    else if (station.x<=7.12 && abs(station.y+2.04)<1.05) wear=.36+.54*(1.-smoothstep(.28,.81,abs(station.y+1.82+stagger)));
  }
  float aboveRail=townPos.y-(8.4+.009*p.x);
  if (abs(aboveRail)<.10) {
    float turn=clamp((p.x-34.)/63.,0.,1.);
    float rail=-23.7+3.6*sin(.058*p.x+.65)+1.4*sin(.11*p.x)+45.5*smoothstep(34.,97.,p.x);
    float slope=.2088*cos(.058*p.x+.65)+.154*cos(.11*p.x)+4.33333*turn*(1.-turn);
    float across=abs(p.y-rail)*inversesqrt(1.+slope*slope);
    if(across<1.02) wear=min(1.,mix(.51+.40*smoothstep(.015,.045,aboveRail),.12,smoothstep(.52,.82,across))+.12*(1.-smoothstep(.04,.18,abs(across-.535))));
  }
  return wear;
}
`

// Irradiance varies with height: the paving in a narrow passage sees less sky than the roof.
// This survey has no illumination colour of its own. The current sky, sun and lamps supply it.
export const siteUniforms = `
uniform sampler2D skyAccess, landSurvey;
uniform vec3 skyRadiance, horizonRadiance, directRadiance, keyVector, glowRadiance;
uniform vec2 glowBearing;
uniform float retainedWater, moistureUptake, snowRetention, townCloud, cloudMix;
uniform vec2 cloudA,cloudB,townWindVector;
#if defined(USE_MAP) && defined(USE_NORMALMAP)
  uniform mat3 mapTransform;
  ${snowTraffic}
#endif
float cloudBand(vec2 p){return .62*sin(p.x*.042+p.y*.021)+.38*sin(p.y*.055-p.x*.017);}
float cloudShadow(vec3 worldDirection){
  float reach=(38.-townPos.y)/(.46+max(0.,worldDirection.y));
  vec2 column=worldDirection.xz*reach;
  float here=mix(cloudBand(townPos.xz+column+cloudA),cloudBand(townPos.xz+column+cloudB),cloudMix);
  float pivot=mix(cloudBand(column+cloudA),cloudBand(column+cloudB),cloudMix);
  float depth=.72*townCloud*(1.-townCloud);
  return clamp((1.-.84*(townCloud+depth*here))/(1.-.84*(townCloud+depth*pivot)),.63,1.36);
}
float spatialHash(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float surfaceGrain(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(spatialHash(i),spatialHash(i+vec2(1,0)),u.x),mix(spatialHash(i+vec2(0,1)),spatialHash(i+1.),u.x),u.y);}
float skySeen(vec4 levels,float h){float a=mix(levels.r,levels.g,smoothstep(.12,2.1,h));a=mix(a,levels.b,smoothstep(2.1,4.7,h));return mix(a,levels.a,smoothstep(4.7,8.2,h));}
`
export const locationLight = `
vec3 outward = normalize(townNormal);
vec2 landUV = ${fieldUV('townPos.xz')};
vec4 site = texture2D(landSurvey,landUV);
float liftOverSoil = townPos.y - (site.r*36.-2.);
float skyView = skySeen(texture2D(skyAccess,landUV+outward.xz*(.41/${fieldSizeGLSL})),liftOverSoil);
float belowCover = 1.-smoothstep(site.a*36.-2.-.60,site.a*36.-2.+.28,townPos.y);
float shelter = site.b*belowCover;
`
export const settling = `
float fleck = surfaceGrain(townPos.xz*1.8+townPos.y*.22)-.5;
float topFace = smoothstep(.18,.87,outward.y+fleck*.24);
float receiveWeather = topFace * (1.-shelter*moistureUptake);
float weatherFilm = townWet*receiveWeather;
diffuseColor.rgb *= 1.-weatherFilm*(.15+.13*moistureUptake);
float coverFraction=0.;
if (townSnow>0. && outward.y>.12) {
  // A fixed valley bearing keeps the snow continuous across adjoining road and roof faces.
  vec2 driftUV=vec2(dot(townPos.xz,vec2(.86,.51)),dot(townPos.xz,vec2(-.51,.86)));
  float drift=surfaceGrain(driftUV*vec2(.57,1.32)+vec2(8.3,4.7)+.29*fleck)-.5;
  float pocket=.67*drift+.33*fleck;
  bool roof=moistureUptake<.5;
  float wear=0., eave=0., overhead=roof ? 0. : shelter;
  float lee=clamp(dot(outward.xz,townWindVector),-1.,1.);
  #if defined(USE_MAP) && defined(USE_NORMALMAP)
    // Finish maps scale the mesh UVs from metres to repeats without rotating them.
    vec2 metres=(vMapUv-mapTransform[2].xy)/vec2(mapTransform[0].x,mapTransform[1].y);
    if (roof) {
      eave=(1.-smoothstep(.06,.50,abs(metres.y)))*(1.-smoothstep(.93,1.,outward.y));
    } else {
      vec2 station=stationAxes(townPos.xz);
      if (abs(station.y+2.04)<1.05 && abs(townPos.y-${railY(stationX).toFixed(3)}-.29)<.20)
        overhead=max(overhead,.83*(1.-smoothstep(6.25,7.1,abs(station.x))));
      wear=trafficWear(metres,fleck,liftOverSoil,site.g,station);
      if (liftOverSoil<1.8) {
        vec4 upwind=texture2D(landSurvey,landUV-townWindVector*1.15/${fieldSizeGLSL});
        lee+=upwind.b*smoothstep(.40,1.5,upwind.a*36.-2.-townPos.y)*(1.-overhead);
      }
    }
  #endif
  float sunward=max(0.,dot(keyVector,outward))*clamp(dot(directRadiance,vec3(.24,.59,.17))*.72,0.,1.);
  float seat=roof ? smoothstep(.12,.65,outward.y) : smoothstep(.16,.80,outward.y);
  float depth=townSnow*snowRetention*seat*(1.-.96*overhead);
  float meltEdge=max(.025,.19+.11*sunward*skyView+.14*wear-.13*lee-.16*eave-(roof ? .08 : .25)*pocket);
  float compacted=.44*wear*smoothstep(.045,.53,depth);
  float powder=smoothstep(meltEdge,meltEdge+.40,depth*(1.-.53*wear))*(.95-.62*wear);
  vec3 snowAlbedo=vec3(.75,.79,.81)*(1.+.09*pocket);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.38,.42,.43),compacted);
  diffuseColor.rgb=mix(diffuseColor.rgb,snowAlbedo,powder);
  coverFraction=compacted+(1.-compacted)*powder;
}
`
export const diffuseBounce = `
vec4 pavementLight=texture2D(streetMap,landUV);
float floorLift=townPos.y-(pavementLight.g*36.-2.);
float contactShade=pavementLight.b*exp(-max(0.,floorLift-.09)*3.6);
float skyOpening = mix(.48,1.,skyView)*(1.-.30*contactShade);
reflectedLight.indirectDiffuse *= skyOpening;
reflectedLight.indirectSpecular *= mix(.62,1.,skyView)*(1.-.19*contactShade);
// A broad horizon glow enters streets from the actual sunrise or sunset bearing.
float horizonOpening=.17+.83*smoothstep(-.52,.96,dot(outward.xz,glowBearing)+outward.y*.27);
float farSky=.22+.78*smoothstep(-.33,.96,-dot(outward.xz,glowBearing)+outward.y*.72);
vec3 skylightArch=skyRadiance*(.72*max(glowRadiance.r,glowRadiance.b))*farSky;
reflectedLight.indirectDiffuse+=diffuseColor.rgb*(glowRadiance*horizonOpening+skylightArch)*skyView*skyView*(1.-.65*contactShade);
float facingCourt=.3+.7*(1.-max(0.,outward.y));
reflectedLight.indirectDiffuse+=diffuseColor.rgb*(1.-skyView)*facingCourt*(horizonRadiance*.048+directRadiance*.012)*vec3(1.,.84,.68);
`
export const reflectedSky = `
vec3 worldFacing = inverseTransformDirection(normal,viewMatrix);
vec3 toEye = vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]);
vec3 ray = reflect(-toEye,worldFacing);
float horizon = smoothstep(-.2,.72,ray.y);
// A broad strip of sky wraps around folded metal; the blue vault and the low solar horizon
// change independently. Rough surfaces integrate a wider region of that sky.
float blur=roughnessFactor*roughnessFactor;
float skyArc=smoothstep(-.16-.30*blur,.57+.32*blur,ray.y);
float sunward=.5+.5*dot(ray.xz,glowBearing);
vec3 fieldLight=mix(horizonRadiance*.27,skyRadiance*(.70+.25*skyArc),skyArc);
fieldLight+=glowRadiance*sunward*sunward*exp(-2.7*abs(ray.y))*(.85-.24*blur);
float edge=pow(1.-clamp(dot(toEye,worldFacing),0.,1.),5.);
vec3 f0=mix(vec3(.037),diffuseColor.rgb,metalnessFactor);
vec3 fresnel=f0+(max(vec3(1.-blur),f0)-f0)*edge;
reflectedLight.indirectSpecular+=fieldLight*fresnel*(.17+.83*skyView)*(.98-.48*blur);
`
export const wetGround = `
float depression=smoothstep(.45,.71,.69*surfaceGrain(townPos.xz*vec2(.64,1.07))+.31*surfaceGrain(townPos.xz*2.9));
float film=depression*retainedWater*receiveWeather*(1.-coverFraction);
float grazing=.05+.18*pow(1.-max(.05,abs(outward.y*.56)),2.);
outgoingLight=mix(outgoingLight,skyRadiance*.57*skyView,film*grazing);
`
