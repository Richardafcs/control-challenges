/* Shutter — CPU camera for the short. Embree supplies intersection queries.
   A rigid assembly is an instance. Two endpoint poses integrate its motion
   over the open shutter. Distances in the set, lights and lens are metres.
   This renderer never supplies an observation to the controller. */
#include <embree4/rtcore.h>
#include <glm/glm.hpp>
#include <glm/gtc/constants.hpp>
#include <glm/gtc/quaternion.hpp>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
#include <omp.h>

namespace py = pybind11;
using namespace glm;
using std::vector;
using F = py::array_t<float, py::array::c_style | py::array::forcecast>;
using I = py::array_t<unsigned, py::array::c_style | py::array::forcecast>;
using u32 = unsigned int;
constexpr float PI = 3.141592653589793f;
constexpr float E = 0.000008f;
inline float saturate(float x) { return clamp(x, 0.f, 1.f); }
inline float sq(float x) { return x * x; }
inline float fifth(float x) { return x * x * x * x * x; }
inline float max3(vec3 v) { return max(max(v.x, v.y), v.z); }
inline vec3 v3(const float *p) { return vec3(p[0], p[1], p[2]); }
inline vec3 unit(vec3 a) { return a * inversesqrt(max(1.e-20f, dot(a, a))); }
inline u32 hash32(u32 x) {
  x = (x ^ (x >> 16)) * 0x7feb352du;
  x = (x ^ (x >> 15)) * 0x846ca68bu;
  return x ^ (x >> 16);
}
inline float rnd(u32 &seed) {
  seed = seed * 1664525u + 1013904223u;
  return float(seed >> 8) * 0x1p-24f;
}
inline vec3 jitter(u32 &seed) { return vec3(rnd(seed) - .5f, rnd(seed) - .5f, rnd(seed) - .5f); }
struct Pixels {
  int w, h;
  vector<vec4> data;
  Pixels(const F &a) {
    if (a.ndim() != 3 || a.shape(2) != 4)
      throw std::runtime_error("RGBA linear image expected");
    h = a.shape(0);
    w = a.shape(1);
    data.resize(h * w);
    std::memcpy(data.data(), a.data(), sizeof(vec4) * h * w);
  }
  inline int back(int i, int n) const { return i < 0 ? n - 1 : i; }
  inline int next(int i, int n) const { return i + 1 >= n ? 0 : i + 1; }
  inline vec4 get(vec2 uv) const {
    vec2 v = fract(uv) * vec2(w, h) - .5f;
    ivec2 q = ivec2(floor(v));
    vec2 a = v - vec2(q);
    int x = back(q.x, w), y = back(q.y, h);
    int xx = next(x, w), yy = next(y, h);
    const vec4 *l = data.data();
    return mix(mix(l[y * w + x], l[y * w + xx], a.x), mix(l[yy * w + x], l[yy * w + xx], a.x), a.y);
  }
};
struct Image {
  vector<Pixels> mip;
  explicit Image(const F &a) {
    mip.emplace_back(a);
    while (mip.back().h >= 8 && mip.back().w >= 8) {
      auto &old = mip.back();
      int w = old.w / 2, h = old.h / 2;
      F arr({h, w, 4});
      auto *p = (vec4 *)arr.mutable_data();
      for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
          auto *ol = old.data.data() + 2 * y * old.w + 2 * x;
          p[y * w + x] = .25f * (ol[0] + ol[1] + ol[old.w] + ol[old.w + 1]);
        }
      mip.emplace_back(arr);
    }
  }
  inline vec4 sample(vec2 uv, float cover) const {
    if (cover <= 1.06f || mip.size() == 1)
      return mip[0].get(uv);
    float lod = log2(cover);
    size_t i = size_t(lod);
    if (i + 1 >= mip.size())
      return mip.back().get(uv);
    return mix(mip[i].get(uv), mip[i + 1].get(uv), lod - float(i));
  }
};
struct Attr {
  vec3 p, n;
  vec2 uv;
  float cavity;
};
struct Tri {
  u32 a, b, c, id;
  float density;
};
struct Rig {
  RTCScene part = nullptr;
  RTCGeometry instance = nullptr;
  vector<Attr> v;
  vector<Tri> f;
  mat4 x0 = mat4(1), x1 = mat4(1);
  bool first = true, move = false, rotating = false;
  quat r0, r1;
};
struct Material {
  vec3 col, lit;
  float rough, metal;
  int img, kind;
  float weather, size, mirror, alpha, bump, sp;
};
struct Light {
  vec3 a, b, c;
  float r, dist, shadow;
  vec3 axis;
  float cutoff, power;
  int group;
};
struct Camera {
  vec3 pos, right, up, look;
  float ang, focus, pupil, squeeze, shiftx, shifty;
};
struct Contact {
  float dist;
  u32 id;
  vec3 n, p, q, surface;
  vec2 uv;
  float dirt, texels;
  mat3 rot;
};
struct Volume {
  vec3 from, direction, tint;
  float width, start, end, angle, softness, falloff, density;
};
struct Studio {
  RTCDevice device;
  RTCScene scene;
  vector<std::unique_ptr<Rig>> sets;
  vector<Image> images;
  vector<Material> mats;
  vector<Light> lamps;
  vec3 ceiling, sky, under, fog;
  float mist, occlusion, reflection;
  int weatherId = -1, quality = 1;
  int hdr = -1, soil = -1, wakes = -1;
  float hdrWeight = 0., gloss = 1., water = 0.;
  void pools(int handle) { wakes = handle; }
  void env(int texture, int road, float intensity, float r, float time) {
    hdr = texture;
    soil = road;
    hdrWeight = intensity;
    gloss = r;
    water = time;
  }
  int jobs;
  const bool production;
  Studio(int n, bool master = false) : jobs(n), production(master) {
    device = rtcNewDevice(("threads=" + std::to_string(n)).c_str());
    if (!device)
      throw std::runtime_error("Embree device creation failed");
    scene = rtcNewScene(device);
    rtcSetSceneFlags(scene, RTC_SCENE_FLAG_DYNAMIC);
    rtcSetSceneBuildQuality(scene, RTC_BUILD_QUALITY_LOW);
  }
  ~Studio() {
    for (auto &i : sets) {
      rtcReleaseGeometry(i->instance);
      rtcReleaseScene(i->part);
    }
    rtcReleaseScene(scene);
    rtcReleaseDevice(device);
  }
  int image(const F &a) {
    images.emplace_back(a);
    return int(images.size()) - 1;
  }
  void overwrite(int i, const F &a) { images.at(i) = Image(a); }
  int add(const F &vs, const I &fs, u32 mask, bool rotating) {
    auto m = std::make_unique<Rig>();
    auto &g = *m;
    g.rotating = rotating;
    if (vs.ndim() != 2 || fs.ndim() != 2 || vs.shape(1) != 9 || fs.shape(1) != 4 || fs.shape(0) == 0)
      throw std::runtime_error("Incomplete geometry");
    g.v.resize(vs.shape(0));
    g.f.resize(fs.shape(0));
    for (int i = 0; i < vs.shape(0); i++) {
      auto p = vs.data(i);
      g.v[i] = {v3(p), v3(p + 3), vec2(p[6], p[7]), p[8]};
    }
    for (int i = 0; i < fs.shape(0); i++) {
      auto ix = fs.data(i);
      const Attr &a = g.v.at(ix[0]), &b = g.v.at(ix[1]), &c = g.v.at(ix[2]);
      float uvArea = abs(determinant(mat2(b.uv - a.uv, c.uv - a.uv)));
      float ar = length(cross(b.p - a.p, c.p - a.p));
      g.f[i] = {ix[0], ix[1], ix[2], ix[3], sqrt(uvArea / max(ar, 1.e-18f))};
    }
    g.part = rtcNewScene(device);
    RTCGeometry geom = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(geom, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, g.v.data(), 0,
                               sizeof(Attr), g.v.size());
    rtcSetSharedGeometryBuffer(geom, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, g.f.data(), 0, sizeof(Tri),
                               g.f.size());
    rtcSetGeometryMask(geom, mask);
    rtcCommitGeometry(geom);
    rtcAttachGeometry(g.part, geom);
    rtcReleaseGeometry(geom);
    // The set is built once per roll. A higher quality per-part BVH
    // amortizes well over the many exposures and shadow rays.
    if (production)
      rtcSetSceneBuildQuality(g.part, RTC_BUILD_QUALITY_HIGH);
    rtcCommitScene(g.part);
    g.instance = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_INSTANCE);
    rtcSetGeometryInstancedScene(g.instance, g.part);
    rtcSetGeometryTimeStepCount(g.instance, 2);
    rtcSetGeometryMask(g.instance, mask);
    u32 i = sets.size();
    rtcAttachGeometryByID(scene, g.instance, i);
    sets.push_back(std::move(m));
    return int(i);
  }
  static mat4 matrix(const float *v) {
    return transpose(
        mat4(vec4(v3(v), v[3]), vec4(v3(v + 4), v[7]), vec4(v3(v + 8), v[11]), vec4(0, 0, 0, 1)));
  }
  void pose(const F &poses) {
    if (poses.size() != sets.size() * 2 * 12)
      throw std::runtime_error("Bad instance motion array");
    for (size_t i = 0; i < sets.size(); i++) {
      Rig &g = *sets[i];
      auto p = poses.data() + i * 24;
      mat4 a = matrix(p), b = matrix(p + 12);
      if (g.first || g.x0 != a || g.x1 != b) {
        // Give static geometry a single transform, including stop-time holds.
        if (production && (g.first || g.move != (a != b)))
          rtcSetGeometryTimeStepCount(g.instance, a == b ? 1 : 2);
        g.first = false;
        g.x0 = a;
        g.x1 = b;
        g.move = (a != b);
        if (g.rotating) {
          g.r0 = normalize(quat_cast(a));
          g.r1 = normalize(quat_cast(b));
          if (dot(g.r0, g.r1) < 0.f)
            g.r1 = -g.r1;
          for (int j = 0; j < (g.move || !production ? 2 : 1); j++) {
            RTCQuaternionDecomposition d;
            rtcInitQuaternionDecomposition(&d);
            quat r = j ? g.r1 : g.r0;
            vec4 t = j ? b[3] : a[3];
            rtcQuaternionDecompositionSetQuaternion(&d, r.w, r.x, r.y, r.z);
            rtcQuaternionDecompositionSetTranslation(&d, t.x, t.y, t.z);
            rtcSetGeometryTransformQuaternion(g.instance, j, &d);
          }
        } else {
          rtcSetGeometryTransform(g.instance, 0, RTC_FORMAT_FLOAT3X4_ROW_MAJOR, p);
          if (g.move || !production)
            rtcSetGeometryTransform(g.instance, 1, RTC_FORMAT_FLOAT3X4_ROW_MAJOR, p + 12);
        }
        rtcCommitGeometry(g.instance);
      }
    }
    rtcCommitScene(scene);
    if (rtcGetDeviceError(device) != RTC_ERROR_NONE)
      throw std::runtime_error("Embree error");
  }
  void configure(const F &materials, const F &lights, const F &air) {
    if (materials.shape(1) != 16 || lights.shape(1) != 18 || air.size() != 16)
      throw std::runtime_error("Invalid look");
    mats.clear();
    lamps.clear();
    for (int i = 0; i < materials.shape(0); i++) {
      auto p = materials.data(i);
      mats.push_back(
          {v3(p), v3(p + 3), p[6], p[7], int(p[8]), int(p[9]), p[10], p[11], p[12], p[13], p[14], p[15]});
    }
    for (int i = 0; i < lights.shape(0); i++) {
      auto p = lights.data(i);
      if (p[6] <= 0 && p[7] <= 0 && p[8] <= 0)
        continue;
      lamps.push_back(
          {v3(p), v3(p + 3), v3(p + 6), p[9], p[10], p[11], v3(p + 12), p[15], p[16], int(p[17])});
    }
    auto f = air.data();
    ceiling = v3(f);
    sky = v3(f + 3);
    under = v3(f + 6);
    fog = v3(f + 9);
    mist = f[12];
    occlusion = f[13];
    reflection = f[14];
    weatherId = int(f[15]);
  }
  static RTCRay ray(vec3 p, vec3 d, float time, float limit, u32 mask) {
    return {p.x, p.y, p.z, E, d.x, d.y, d.z, time, limit, mask, 0, 0};
  }
  inline bool blocked(vec3 p, vec3 d, float time, float limit) const {
    RTCRay r = ray(p, d, time, limit, 2u);
    rtcOccluded1(scene, &r);
    return r.tfar < 0.f;
  }
  inline bool cast(vec3 p, vec3 d, float time, u32 mask, Contact &c) const {
    RTCRayHit hit;
    hit.ray = ray(p, d, time, 4096.f, mask);
    hit.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &hit);
    if (hit.hit.geomID == RTC_INVALID_GEOMETRY_ID)
      return false;
    auto &g = *sets[hit.hit.instID[0]];
    const Tri &f = g.f[hit.hit.primID];
    const Attr &a = g.v[f.a], &b = g.v[f.b], &e = g.v[f.c];
    float u = hit.hit.u, v = hit.hit.v, w = 1.f - u - v;
    c.dist = hit.ray.tfar;
    c.p = p + c.dist * d;
    c.q = a.p * w + b.p * u + e.p * v;
    vec3 local = a.n * w + b.n * u + e.n * v;
    mat3 rot = g.move ? mat3(g.x0) * (1.f - time) + mat3(g.x1) * time : mat3(g.x0);
    if (g.rotating && g.move)
      rot = mat3_cast(slerp(g.r0, g.r1, time));
    c.n = unit(rot * local);
    c.rot = rot;
    vec3 face = unit(rot * v3(&hit.hit.Ng_x));
    if (dot(face, d) > 0.f)
      face = -face;
    if (dot(c.n, face) < 0.f)
      c.n = -c.n;
    if (dot(c.n, d) > 0.f)
      c.n = face;
    c.surface = face;
    c.uv = w * a.uv + u * b.uv + v * e.uv;
    c.id = f.id;
    c.texels = f.density;
    c.dirt = a.cavity * w + b.cavity * u + e.cavity * v;
    return true;
  }
  inline vec3 panorama(vec3 d, float blur) const {
    if (hdr < 0)
      return vec3(0);
    auto &p = images[hdr];
    vec3 ld = normalize(d);
    vec2 uv(.5f + atan2(ld.x, ld.y) * (.5f / PI), .5f - asin(clamp(ld.z, -1.f, 1.f)) / PI);
    return vec3(p.sample(uv, max(1.f, blur * float(p.mip[0].w)))) * hdrWeight;
  }
  inline vec3 dome(vec3 d) const {
    float up = saturate(d.z), down = saturate(-d.z);
    return mix(mix(sky, ceiling, up), under, down);
  }
  inline vec3 misted(vec3 c, float distance) const {
    float a = exp(-distance * mist);
    return c * a + fog * (1.f - a);
  }
  // Spherical lights and finite strips. Evaluate each glossy lobe towards
  // the part of the tube nearest its reflection instead of its midpoint.
  inline vec3 direct(const Light &l, vec3 from, vec3 n, vec3 v, vec3 refl, float nv, vec3 base, vec3 f0,
                     float rough, float time, u32 &seed, bool secondary) const {
    if (l.group == 2 && secondary)
      return vec3(0);
    vec3 a = l.a - from;
    vec3 b = l.b - l.a;
    float bb = dot(b, b);
    float t = bb > 1e-10f ? saturate(-dot(a, b) / bb) : 0.f;
    vec3 ac = a + t * b;
    float d2 = dot(ac, ac);
    if (d2 >= l.dist * l.dist)
      return vec3(0);
    float id = inversesqrt(d2 + 1e-14f);
    vec3 L = ac * id;
    float nl = dot(n, L);
    if (nl <= -.02f)
      return vec3(0);
    float at = sq(1.f - sq(d2 / (l.dist * l.dist))) / (d2 + l.r * l.r + .000001f);
    if (l.cutoff > -.999f) {
      float cos = dot(-L, l.axis);
      if (cos <= l.cutoff)
        return vec3(0);
      at *= smoothstep(l.cutoff, l.power, cos);
    }
    if (at < 1.e-6f)
      return vec3(0);
    float lit = 1.f;
    if (l.shadow > 0.f && !secondary && quality > 0 && at * l.shadow * max3(l.c) > .004f) {
      vec3 tgt = ac;
      if (quality >= 2) {
        auto p = jitter(seed);
        tgt += p * (1.47f * l.r);
        if (bb > 1e-10f)
          tgt += (saturate(t + p.x * .55f) - t) * b;
      }
      if (blocked(from, tgt, time, .995f))
        lit = 1.f - l.shadow;
    }
    vec3 f = base * max(nl, 0.f);
    if (!secondary || max3(f0) > .25f) {
      float B = dot(b, refl);
      float j = bb > 1e-10f ? saturate((dot(a, refl) * B - dot(a, b)) / (bb - B * B + 1e-10f)) : 0.f;
      vec3 src = a + j * b;
      float sdist = length(src);
      float angle = l.r / (sdist + .0001f);
      vec3 centre = dot(src, refl) * refl - src;
      vec3 spec = unit(src + centre * min(1.f, l.r / (length(centre) + 1.e-9f)));
      vec3 h = unit(spec + v);
      float nh = saturate(dot(n, h));
      float vh = saturate(dot(v, h));
      float ns = saturate(dot(n, spec));
      float k = rough * rough;
      float kk = k * k;
      float ss = 1.f + nh * nh * (kk - 1.f);
      float g = 1.f / (mix(2.f * nv, 1.f, k) * mix(2.f * ns, 1.f, k) + .001f);
      float df = sq(kk / (k + .5f * angle)) / (ss * ss + 1e-10f) * g * ns;
      vec3 fres = f0 + (vec3(1) - f0) * fifth(1.f - vh);
      float tube = max(1.f, length(b) / (l.r * 2.f + sdist * k));
      f += fres * min(90.f, df / tube);
    }
    return lit * at * l.c * f;
  }
  vec3 radiance(vec3 org, vec3 d, float time, u32 &seed, float px, float &depth, int bounce = 0,
                int transparent = 0) const {
    Contact h;
    if (!cast(org, d, time, bounce == 0 ? 1u : 4u, h)) {
      depth = 500.f;
      return hdr >= 0 && bounce ? misted(panorama(d, px * .23f), 17.8f) : mix(dome(d), fog, .72f);
    }
    depth = h.dist;
    auto &m = mats[h.id];
    vec3 n = h.n;
    float view = max(.06f, -dot(n, d));
    float footprint = px * h.dist;
    float resolution = footprint * rsqrt_safe(view);
    vec3 col = m.col;
    vec3 self = m.lit;
    float alpha = m.alpha, rough = m.rough, metal = m.metal;
    if (m.kind == 11) {
      // Printed conductive lacquer on the upper face of the rubber.
      // The lamp holds the coordinates and age of a real contact event.
      self = vec3(0.f);
      if (h.q.z > .00398f) {
        const Image &im = images[m.img];
        vec2 face = vec2(h.q);
        vec2 uv = vec2(.5f) + vec2(face.y, -face.x) / .104f;
        auto tex = im.sample(uv, resolution * float(im.mip[0].w) / .104f);
        col = mix(col, vec3(tex), tex.a);
        rough *= 1.f - .33f * tex.a;
        if (m.lit.z > 0) {
          float delta = m.lit.z;
          float d = length(face - vec2(m.lit)) * 1000.f;
          float r = delta * 1.27f;
          float spread = resolution * 1220.f;
          float width = sqrt(1.37f + spread * spread);
          float core = exp(-.72f * sq((d - r) / width)) * 1.22f / width;
          float drift = exp(-.24f * sq((d - r * .91f) / width));
          float fill = exp(-.4f * sq(d / (2.f + delta * .82f)));
          float hot = exp(-.073f * delta);
          self = mix(vec3(.38f, 1.27f, 1.75f), vec3(2.46f, .73f, .27f), step(m.col.g, m.col.r)) * hot *
                 (1.65f * core + .23f * drift + .614f * fill);
        }
      }
    } else if (m.img >= 0) {
      const Image &im = images[m.img];
      const Pixels &t = im.mip[0];
      auto tex = im.sample(h.uv, h.texels * sqrt(float(t.w * t.h)) * resolution);
      if (m.kind == 5) {
        col = mix(col, vec3(tex), tex.a);
        self *= vec3(tex) * tex.a;
      } else if (m.kind == 6) {
        rough *= tex.x;
      } else if (m.kind == 7) {
        col = mix(col, col * vec3(tex), tex.a);
        self *= vec3(tex) * tex.a;
      } else {
        col *= vec3(tex);
        self *= vec3(tex);
        alpha *= tex.a;
      }
    }
    if (m.kind == 1 && alpha >= .999f)
      return misted(self, h.dist);
    if (alpha < .001f && transparent < 5) {
      float z;
      auto behind = radiance(h.p + E * d, d, time, seed, px, z, bounce, transparent + 1);
      depth += z;
      return misted(behind, h.dist);
    }
    // Artist-generated maps in local part coordinates. Separating paint wear
    // and fine roughness keeps scuffs attached as a link moves.
    if (m.kind == 9 && soil >= 0) {
      // Linear RGBA map stores wet fraction, bump gradient and local variation of the polish.
      auto &road = images[soil];
      vec2 uv = vec2(h.q) / m.size;
      float cov = footprint * float(road.mip[0].w) / m.size;
      vec4 far = road.sample(uv, cov);
      vec4 near = road.sample(uv * 4.17f + vec2(.52f, -.39f), cov * 4.17f);
      float wet = mix(smoothstep(.3f, .68f, far.x * .79f + near.x * .21f), 1.f, saturate(m.weather));
      float g = m.bump * mix(1.19f, .041f, wet);
      vec2 slope = (vec2(far.y, far.z) - .5f) * .4f + (vec2(near.y, near.z) - .5f);
      vec2 wave =
          vec2(sin(h.q.x * 52.f + h.q.y * 82.f + water), cos(h.q.y * 79.f + h.q.x * 6.f + water * 1.31f));
      vec2 ripples = vec2(0);
      if (wakes >= 0) {
        auto &pool = images[wakes];
        ripples = vec2(pool.sample(vec2(h.q) / 3.84f, resolution * pool.mip[0].w / 3.84f));
      }
      n = unit(n + vec3(g * slope + wet * (.0017f * wave + ripples), 0));
      col *= mix(.9f, .31f, wet) * (.45f + near.w);
      rough = mix(rough * (near.w + .65f), .041f + .05f * near.w, wet);
      metal = mix(m.metal, .085f, wet);
    } else if (m.weather > 0.f && weatherId >= 0 && resolution < m.size * .04f) {
      auto &im = images[weatherId];
      vec3 q = h.q / m.size;
      vec3 u = vec3(1.f, .33f, -.21f), v = vec3(.05f, .89f, 1.f);
      vec2 uv(dot(u, q), dot(v, q));
      float p = rescale(resolution, m.size) * im.mip[0].w;
      auto pat = im.sample(uv, p);
      float wear = m.weather;
      float stain = (pat.x - .48f) * wear;
      float scratch = pat.y * wear;
      col *= max(.15f, 1.f + .54f * stain - .44f * scratch);
      rough = clamp(rough + .43f * stain + .20f * scratch, .073f, .98f);
      if (m.kind == 3) { // chipped enamel
        float loss = saturate((pat.x * wear - .76f) * 7.f + 1.5f * scratch);
        col = mix(col, vec3(.28f, .265f, .22f), loss);
        metal = mix(metal, .75f, loss);
      }
      vec3 tilt = h.rot * ((pat.z - .5f) * u + (pat.w - .5f) * v);
      n = unit(n + (tilt - dot(n, tilt) * n) * (m.bump * wear));
      self *= max(.1f, 1.f + .15f * stain - .32f * scratch);
    }
    if (m.kind == 1 && alpha >= .999f)
      return misted(self, h.dist);
    if (m.kind == 12 && bounce == 0 && transparent < 2) {
      // Rain on the enamel. Bend a ray through both sides of a bead
      // when it clears the underlying surface. Menisci use a single
      // entry interface. No caustic photons are thrown into the set.
      float z;
      constexpr float waterIOR = 1.333f;
      vec3 g = h.surface;
      vec3 refl = reflect(d, n);
      vec3 inward = refract(d, n, 1.f / waterIOR);
      vec3 front = h.p + g * (2.1f * E);
      vec3 rear = h.p - g * (2.1f * E);
      vec3 transmitted = inward;
      Contact exit;
      if (cast(rear, inward, time, 1u, exit) && exit.id == h.id) {
        vec3 through = refract(inward, exit.n, waterIOR);
        if (dot(through, through) > .97f)
          transmitted = through;
        rear = exit.p - exit.surface * (2.35f * E);
      }
      auto behind = radiance(rear, transmitted, time, seed, px * 1.3f, z, 0, transparent + 1);
      auto mirror = radiance(front, refl, time, seed, px * 3.7f + .003f, z, 1, transparent + 1);
      float nv = saturate(-dot(n, d));
      vec3 f0 = vec3(.02037f);
      vec3 shade = mix(behind * vec3(.972f, .992f, .995f), mirror, .02037f + .98f * fifth(1.f - nv));
      for (const Light &l : lamps)
        shade += direct(l, front, n, -d, refl, nv, vec3(0.f), f0, .143f, time, seed, false);
      return misted(shade + self, h.dist);
    }
    if (m.kind == 10 && bounce == 0) {
      // Macroscopic optical coating. Use the visible reflector instead of
      // counting its virtual tube light again at every intersection.
      vec3 dir = reflect(d, n);
      vec3 offset = h.p + h.surface * (2.5f * E);
      float z;
      if (quality > 1)
        dir = unit(dir + jitter(seed) * sq(rough) * .48f);
      auto image = radiance(offset, dir, time, seed, px * 4.f + .00024f, z, 1, transparent);
      return misted(self + col * image, h.dist);
    }
    float nv = saturate(-dot(n, d));
    vec3 refl = reflect(d, n);
    vec3 offset = h.p + h.surface * (2.5f * E);
    vec3 diffuse = col * (1.f - metal);
    vec3 f0 = mix(vec3(.041f * m.sp), col, metal);
    vec3 result = self;
    if (m.kind == 8 || m.kind == 13) {
      // The interface of the little light bulb is thin, translucent polymer.
      // Warm boundary wrap is an artistic approximation of diffuse transmission.
      float edge = pow(1.f - nv, 2.5f);
      // Integrated path through the moulded shell. There is no emissive
      // rim left when the filament goes out.
      float mu = sqrt(.54f + .46f * nv * nv);
      float wall = .63f + .37f * exp(-.78f * (1.f / mu - 1.f));
      result = self * wall * (1.f + .22f * edge);
      float warm = saturate(max3(m.lit) * 1.84f);
      result += warm * vec3(.42f, .21f, .047f) * edge;
      diffuse *= .71f;
      if (m.kind == 13) {
        // The film's amber bulb. Give the upper hemisphere the long
        // reflection of the overhead strip and let the shell absorb
        // more of the short wavelengths towards the shaded pole.
        float top = saturate(.51f + .37f * n.z - .17f * n.x - .13f * n.y);
        float facing = 1.f - nv;
        float glow = mix(.42f, 1.21f, top);
        vec3 filter = mix(vec3(.96f, .36f, .14f), vec3(1.04f, 1.25f, 1.18f), top);
        result = self * (wall * glow) * filter;
        result += warm * ((.28f + .72f * top) * vec3(.57f, .29f, .097f) * pow(facing, 1.48f) +
                          vec3(.18f, .077f, .06f) * facing * facing * facing);
        f0 = vec3(.073f);
        diffuse *= 1.13f;
        rough = max(.172f, .63f * rough);
      }
    }
    if (m.kind != 1) {
      vec3 amb = dome(n);
      if (hdr >= 0 && hdrWeight > .025f)
        amb += panorama(n, .234f) * .2f;
      float occ = 1.f;
      if (!bounce && occlusion > 0.f && quality > 1) {
        vec3 raydir = unit(n + unit(jitter(seed)));
        if (dot(raydir, h.surface) > 0.f && blocked(offset, raydir, time, .012f + rnd(seed) * .077f))
          occ -= occlusion;
      }
      result += amb * diffuse * (h.dirt * occ);
      for (const Light &l : lamps) {
        auto lamp = direct(l, offset, n, -d, refl, nv, diffuse, f0, rough, time, seed, bounce > 0);
        result += lamp * (h.dirt * mix(.6f, 1.f, occ));
      }
      vec3 env = dome(refl);
      if (hdr >= 0 && gloss > 0.f && (!bounce || max3(f0) > .34f))
        env += panorama(refl, .18f * rough * rough + .004f) * gloss;
      float k = (1.f - rough) * (1.f - rough);
      vec3 F = (f0 + (max(vec3(1.f - rough), f0) - f0) * fifth(1.f - nv)) * h.dirt * occ;
      if (bounce == 0 && quality > 0 && reflection * m.mirror > 0.f && dot(refl, h.surface) > .001f &&
          rough < .82f && max3(F) * k > .0045f) {
        vec3 rr = refl;
        float z = 0;
        if (quality > 1)
          rr = unit(rr + jitter(seed) * sq(rough) * .73f);
        vec3 image = radiance(offset, rr, time, seed, px + sq(rough) * .22f, z, bounce + 1, transparent);
        float blend =
            saturate(m.mirror * reflection) * pow(1.f - saturate(rough), m.kind == 9 ? .56f : 1.45f);
        image = min(image, vec3(2.f + 3.5f / (rough * rough + .03f)));
        env = mix(env, image, blend);
      }
      result += env * F;
      if (m.kind == 2)
        alpha = saturate(alpha + max3(F));
    }
    if (alpha < .999f && transparent < 5) {
      float z;
      vec3 behind = radiance(h.p + E * d, d, time, seed, px, z, bounce, transparent + 1);
      result = (1.f - alpha) * behind + (m.kind == 2 ? result : result * alpha);
      if (alpha < .33f)
        depth += z;
    }
    return misted(result, h.dist);
  }
  static float rescale(float x, float y) { return x / max(y, 1.e-6f); }
  static float rsqrt_safe(float a) { return inversesqrt(max(a, .001f)); }
  static Camera cam(const float *p) {
    return {v3(p), v3(p + 3), v3(p + 6), v3(p + 9), p[12], p[13], p[14], p[15], p[16], p[17]};
  }
  // Single scattering inside cones of light. Sample in world space and test
  // visibility to the light through the same scene that supplied the depth.
  F scatter(const F &depth, const F &lens, const F &beams, int num, int step, int seed) {
    if (beams.shape(1) != 16 || depth.ndim() != 2 || step < 1)
      throw std::runtime_error("Invalid volume data");
    const Camera a = cam(lens.data());
    const float *z = depth.data();
    int h = depth.shape(0), w = depth.shape(1), dw = (w + step - 1) / step, dh = (h + step - 1) / step;
    vector<Volume> lights;
    for (int i = 0; i < beams.shape(0); i++) {
      auto t = beams.data(i);
      lights.push_back({v3(t), unit(v3(t + 3)), v3(t + 6), t[9], t[10], t[11], t[12], t[13], t[14], t[15]});
    }
    F out({dh, dw, 3});
    vec3 *q = (vec3 *)out.mutable_data();
    {
      py::gil_scoped_release pause;
#pragma omp parallel for schedule(dynamic, 1) num_threads(jobs)
      for (int j = 0; j < dh; j++)
        for (int i = 0; i < dw; i++) {
          int x = min(w - 1, i * step + step / 2), y = min(h - 1, j * step + step / 2);
          u32 state = hash32(u32(j * dw + i) + u32(seed) * 0x9e3779b9u);
          vec3 d = unit(a.look + a.right * ((2.f * (x + .5f) / w - 1.f + a.shiftx) * a.ang) +
                        a.up * ((1.f - 2.f * (y + .5f) / h + a.shifty) * a.ang * (h / float(w))));
          vec3 sum = vec3(0);
          for (const auto &l : lights) {
            vec3 rel = a.pos - l.from;
            float v = dot(d, rel);
            float rad = l.end * sqrt(1.f + sq(l.angle)) + l.width;
            float delta = v * v - dot(rel, rel) + rad * rad;
            if (delta < 0)
              continue;
            float half = sqrt(delta);
            float lo = max(0.f, -v - half), hi = min(-v + half, z[y * w + x]);
            if (hi <= lo)
              continue;
            float dt = (hi - lo) / num;
            float z0 = lo + rnd(state) * dt;
            float k = 0.f;
            for (int sample = 0; sample < num; sample++) {
              float dist = z0 + dt * sample;
              vec3 toRay = rel + d * dist;
              float along = dot(toRay, l.direction);
              if (along < l.start || along > l.end)
                continue;
              float w = l.width + l.angle * along;
              float radial = dot(toRay, toRay) - along * along;
              if (radial >= w * w)
                continue;
              float edge = 1.f - smoothstep(l.softness * l.softness, 1.f, radial / (w * w));
              float falloff =
                  (1.f - smoothstep(.55f, 1.f, along / l.end)) / (1.f + along * along * l.falloff);
              float phase = 1.f + .8f * sq(saturate(-dot(l.direction, d)));
              if (l.density >= 0.f && blocked(l.from, toRay, .5f, .998f))
                continue;
              k += edge * falloff * phase * exp(-dist * mist);
            }
            sum += k * dt * l.tint * abs(l.density);
          }
          q[j * dw + i] = sum;
        }
    }
    return out;
  }
  // Analytic shutter streaks for the drops in the portion of the street
  // open to the sky. Project the two endpoints in their own camera frames.
  // No image-plane particles are placed over the cabinet or under the awning.
  F rain(const F &depth, const F &lens, const F &drops, float density) {
    if (lens.size() != 36 || depth.ndim() != 2 || drops.ndim() != 2 || drops.shape(1) != 10)
      throw std::runtime_error("Rain layers");
    int w = depth.shape(1), h = depth.shape(0);
    F out({h, w, 3});
    auto *layer = (vec3 *)out.mutable_data();
    std::fill_n(layer, w * h, vec3(0));
    const float *z = depth.data();
    const Camera a = cam(lens.data()), b = cam(lens.data() + 18);
    auto point = [&](const Camera &c, vec3 p) -> vec2 {
      vec3 v = p - c.pos;
      float k = w / (2.f * c.ang * max(.001f, dot(v, c.look)));
      return vec2((1.f - c.shiftx) * .5f * w + k * dot(v, c.right),
                  (1.f + c.shifty) * .5f * h - k * dot(v, c.up));
    };
    {
      py::gil_scoped_release pause;
      for (int i = 0; i < drops.shape(0); i++) {
        auto d = drops.data(i);
        vec3 p = v3(d), q = v3(d + 3), mid = (p + q) * .5f;
        vec3 sight = mid - .5f * (a.pos + b.pos);
        float along = dot(sight, a.look);
        if (along < (d[9] < 0.f ? .032f : .17f) || along > 32.f)
          continue;
        vec2 x = point(a, p), y = point(b, q);
        vec2 centre = (x + y) * .5f;
        if (centre.x < -.125 * w || centre.y < -.125 * h || centre.x > 1.125 * w || centre.y > 1.125 * h)
          continue;
        float dist = length(sight);
        vec3 view = sight / dist;
        vec2 delta = y - x;
        float len = length(delta);
        if (len > 1.48f * h)
          continue;
        int at = clamp(int(centre.y), 0, h - 1) * w + clamp(int(centre.x), 0, w - 1);
        if (dist > z[at] + .22f && len < 9)
          continue;
        float f = .5f * w / (a.ang * along);
        float radius = d[6] * f;
        float coc = abs(.5f * (a.pupil + b.pupil) * (1.f - along / a.focus)) * f;
        float r = clamp(.375f + sqrt(radius * radius + coc * coc) * .62f, .376f, .017f * w);
        float amount = d[7] * density * min(1.5f, sq((.102f + radius) / r)) * min(1.f, 17.f / (len + 1.f));
        if (amount < .00011f)
          continue;
        // Soft illumination at the drop, with grazing backlight and the
        // specular of nearby storefront tubes. d[8] is variation in scattering.
        vec3 beam = vec3(.0034f, .0079f, .013f);
        for (const Light &l : lamps) {
          if (l.dist < .49f)
            continue;
          vec3 ab = l.b - l.a;
          vec3 rel = l.a - mid;
          vec3 t = rel + saturate(-dot(ab, rel) / (dot(ab, ab) + 1.e-9f)) * ab;
          float u = dot(t, t);
          if (u > l.dist * l.dist)
            continue;
          float phase = saturate(dot(t, view) * inversesqrt(u + .00001f));
          float direct = .129f + 1.8f * sq(phase);
          float cut = sq(1.f - u / (l.dist * l.dist));
          beam += l.c * (direct * cut / (.052f + u));
        }
        beam = clamp(beam * d[8] * amount * exp(-mist * dist), vec3(0), vec3(5.f));
        if (d[9] < 0.f) { // self-lit mist for the short gust, d[8] mixes hot and cold
          beam = amount * mix(vec3(.21f, .74f, 1.06f), vec3(.83f, .96f, .87f), d[8]);
        }
        if (max3(beam) < .0001f)
          continue;
        int m = 1 + int(r * 2.58f);
        int x0 = max(0, int(min(x.x, y.x)) - m), x1 = min(w, int(max(x.x, y.x)) + m);
        int y0 = max(0, int(min(x.y, y.y)) - m), y1 = min(h, int(max(x.y, y.y)) + m);
        float il = 1.f / (.0001f + dot(delta, delta));
        for (int j = y0; j < y1; j++)
          for (int k = x0; k < x1; k++) {
            int idx = j * w + k;
            if (z[idx] + .003f < dist)
              continue;
            vec2 rel = vec2(k + .5f, j + .5f) - x;
            float t = saturate(dot(rel, delta) * il);
            vec2 near = rel - delta * t;
            float q = (sq(near.x) + sq(near.y)) / (r * r);
            if (q > 5.96f)
              continue;
            float value = exp(-.92f * q) * (.56f + t * (1.f - t) * 1.53f) * min(1.f, (r + len) / (r * 2.f));
            layer[idx] += beam * value;
          }
      }
    }
    return out;
  }

  F pick(const F &input) {
    if (input.ndim() != 2 || input.shape(1) < 6)
      throw std::runtime_error("Supply origin and direction");
    F output({int(input.shape(0)), 2, 11});
    std::fill_n(output.mutable_data(), output.size(), -1.f);
    for (int i = 0; i < input.shape(0); i++) {
      vec3 p = v3(input.data(i)), d = unit(v3(input.data(i) + 3));
      for (int bounce = 0; bounce <= 1; bounce++) {
        float *q = output.mutable_data(i, bounce);
        Contact c;
        if (!cast(p, d, .5f, bounce ? 4u : (input.shape(1) == 6 ? 1u : unsigned(input.data(i)[6])), c)) {
          std::fill_n(q, 11, -1.f);
          break;
        }
        q[0] = c.id;
        q[1] = c.dist;
        for (int j = 0; j < 3; j++) {
          q[2 + j] = c.p[j];
          q[5 + j] = c.n[j];
          q[8 + j] = c.surface[j];
        }
        d = reflect(d, c.n);
        p = c.p + c.surface * (2.5f * E);
      }
    }
    return output;
  }
  // Master only. Per-pixel and per-frame digitally shifted 5-D Sobol
  // nets stratify film, pupil and time. The pilot estimate at pixel p
  // only allocates work to its neighbours. A rare bright ray at p cannot
  // reduce its own weight in the final average.
  struct Net {
    uvec4 lens;
    u32 time;
  };
  vector<Net> sobol;
  double meanSpp = 0.;
  void sequence(const I &nums) {
    if (nums.ndim() != 3 || nums.shape(0) != 128 || nums.shape(1) != 64 || nums.shape(2) != 5)
      throw std::runtime_error("128 x 64 x 5 Sobol samples required");
    sobol.resize(128 * 64);
    for (int i = 0; i < int(sobol.size()); i++) {
      auto p = nums.data() + i * 5;
      sobol[i] = {uvec4(p[0], p[1], p[2], p[3]), p[4]};
    }
  }
  static vec3 metric(vec3 col) {
    col = max(col, vec3(0.f));
    return sqrt(col / (col + .73f));
  }
  static int sampleCount(const vec4 *m, int w, int h, int x, int y, int n) {
    if (!x || x == w - 1 || !y || y == h - 1)
      return n;
    const vec4 *c = m + (x + y * w);
    const vec4 p = c[-1], q = c[1], r = c[-w], s = c[w];
    float spread = .25f * (p.w + q.w + r.w + s.w);
    vec3 dx = vec3(q) - vec3(p), dy = vec3(s) - vec3(r);
    float detail = spread + .00425f * (dot(dx, dx) + dot(dy, dy));
    return n * (detail > sq(.156f) ? 4 : detail > sq(.064f) ? 2 : 1);
  }
  void master(vec4 *out, int w, int h, int n, const Camera &a, const Camera &b, int noise) {
    const int pilot = 4;
    if (sobol.empty() || n < 4 || n > 16)
      throw std::runtime_error("Pass an initial sequence and 4–16 base samples for adaptive exposures");
    float asp = float(h) / float(w);
    int tasks = (w + 31) / 32 * ((h + 7) / 8);
    vector<vec4> proxy(w * h);
    long long count = 0;
    py::gil_scoped_release pause;
    for (int pass = 0; pass < 2; pass++) {
#pragma omp parallel for schedule(dynamic, 2) num_threads(jobs) reduction(+ : count)
      for (int task = 0; task < tasks; task++) {
        int l = task % ((w + 31) / 32) * 32, q = task / ((w + 31) / 32) * 8;
        for (int y = q; y < min(h, q + 8); y++)
          for (int x = l; x < min(w, l + 32); x++) {
            int j = x + y * w;
            int steps = pass ? sampleCount(proxy.data(), w, h, x, y, n) : pilot;
            u32 base = hash32(j + 0x9e3779b9u * noise);
            const Net *pts = sobol.data() + 64 * (base & 127u);
            uvec4 shift(hash32(base + 1), hash32(base + 2), hash32(base + 3), hash32(base + 4));
            u32 dt = hash32(base + 5);
            vec3 sum(0.f), guide(0.f);
            float front = 4096.f, c2 = 0.f;
            if (pass) {
              sum = vec3(out[j]);
              front = out[j].w;
              count += steps;
            }
            for (int k = pass ? pilot : 0; k < steps; k++) {
              u32 seed = hash32(base ^ ((k + 17u) * 0x85ebca6bu));
              vec4 s = (vec4((pts[k].lens ^ shift) >> 9u) + .5f) * 0x1p-23f;
              float time = (float((dt ^ pts[k].time) >> 9) + .5f) * 0x1p-23f;
              vec3 pos = mix(a.pos, b.pos, time), right = mix(a.right, b.right, time),
                   up = mix(a.up, b.up, time), look = mix(a.look, b.look, time);
              float ang = mix(a.ang, b.ang, time);
              float focus = mix(a.focus, b.focus, time);
              float r = mix(a.pupil, b.pupil, time) * sqrt(s.w);
              float t = 2.f * PI * s.z;
              vec3 offset = right * (r * cos(t) * a.squeeze) + up * (r * sin(t));
              float dx = (2.f * (x + s.x) / w - 1.f + a.shiftx) * ang;
              float dy = (1.f - 2.f * (y + s.y) / h + a.shifty) * ang * asp;
              vec3 d = unit(look + right * dx + up * dy - offset / focus);
              float z;
              vec3 color = min(radiance(pos + offset, d, time, seed, 2.f * ang / w, z), vec3(128.f));
              sum += color;
              front = min(front, z);
              if (!pass) {
                vec3 v = metric(color);
                guide += v;
                c2 += dot(v, v);
              }
            }
            if (pass)
              out[j] = vec4(sum / float(steps), front);
            else {
              proxy[j] = vec4(guide / float(pilot),
                              max(0.f, c2 - dot(guide, guide) / float(pilot)) / (3.f * (pilot - 1)));
              out[j] = vec4(sum, front);
            }
          }
      }
    }
    meanSpp = double(count) / (w * h);
  }
  F shoot(int w, int h, int spp, const F &lenses, int mode, int noise) {
    if (lenses.size() != 36 || spp < 1 || w <= 0 || h <= 0)
      throw std::runtime_error("Camera arguments");
    quality = mode;
    Camera a = cam(lenses.data()), b = cam(lenses.data() + 18);
    F result({h, w, 4});
    vec4 *out = (vec4 *)result.mutable_data();
    if (mode == 3) {
      master(out, w, h, spp, a, b, noise);
      return result;
    }
    meanSpp = spp;
    float asp = float(h) / float(w);
    int tasks = (w + 31) / 32 * ((h + 7) / 8);
    vector<vec4> samples;
    vector<float> ts;
    for (int k = 0; k < spp; k++) {
      float i = k + .5f;
      samples.emplace_back(fract(.754877666f * i), fract(.569840296f * i), fract(.381966011f * i), i / spp);
      ts.push_back(fract(i * .618033989f));
    }
    {
      py::gil_scoped_release pause;
#pragma omp parallel for schedule(dynamic, 2) num_threads(jobs)
      for (int task = 0; task < tasks; task++) {
        int l = task % ((w + 31) / 32) * 32, q = task / ((w + 31) / 32) * 8;
        for (int y = q; y < min(h, q + 8); y++)
          for (int x = l; x < min(w, l + 32); x++) {
            u32 base = hash32(x + u32(y) * w + 0x9e3779b9u * noise);
            u32 seed = base;
            // Interleave a subset of primary and pupil samples between neighbours.
            vec4 rot(rnd(seed), rnd(seed), rnd(seed), rnd(seed));
            float dt = rnd(seed);
            vec3 sum(0);
            float front = 4096.f;
            for (int k = 0; k < spp; k++) {
              vec4 s = fract(rot + samples[k]);
              float time = fract(dt + ts[k]);
              if (spp == 1 && mode < 2) {
                s = vec4(.5f, .5f, .5f, 0.f);
                time = .5f;
              }
              vec3 pos = mix(a.pos, b.pos, time), right = mix(a.right, b.right, time),
                   up = mix(a.up, b.up, time), look = mix(a.look, b.look, time);
              float ang = mix(a.ang, b.ang, time);
              float focus = mix(a.focus, b.focus, time);
              float r = mix(a.pupil, b.pupil, time) * sqrt(s.w);
              float t = 2.f * PI * s.z;
              vec3 offset = right * (r * cos(t) * a.squeeze) + up * (r * sin(t));
              float dx = (2.f * (x + s.x) / w - 1.f + a.shiftx) * ang;
              float dy = (1.f - 2.f * (y + s.y) / h + a.shifty) * ang * asp;
              vec3 d = unit(look + right * dx + up * dy - offset / focus);
              float z;
              vec3 color = radiance(pos + offset, d, time, seed, 2.f * ang / w, z);
              sum += min(color, vec3(128.f));
              front = min(front, z);
            }
            out[x + y * w] = vec4(sum / float(spp), front);
          }
      }
    }
    return result;
  }
};
PYBIND11_MODULE(shutter, m) {
  py::class_<Studio>(m, "Studio")
      .def(py::init<int>())
      .def(py::init<int, bool>())
      .def("image", &Studio::image)
      .def("overwrite", &Studio::overwrite)
      .def("add", &Studio::add)
      .def("pose", &Studio::pose)
      .def("configure", &Studio::configure)
      .def("sequence", &Studio::sequence)
      .def_readonly("mean_spp", &Studio::meanSpp)
      .def("rain", &Studio::rain)
      .def("pools", &Studio::pools)
      .def("pick", &Studio::pick)
      .def("shoot", &Studio::shoot)
      .def("environment", &Studio::env)
      .def("scatter", &Studio::scatter);
}
