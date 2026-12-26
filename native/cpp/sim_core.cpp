// C++17 freestanding. Layout compartilhado com src/core/wasmSim.js.
// O chamador integra em passos de 1/120 s. Não há heap, libc ou imports.
namespace {
constexpr int MAX_COLS = 384, ROW = 16, ROWS = 12, CELL = 128;
constexpr double EPS = .0001;
struct Box {
  float x0, y0, z0, x1, y1, z1, soft, barrier;
};
struct Body {
  float x, y, z, vx, vy, vz, r, h, on, step, dt, gravity;
  float kind, dirX, dirZ, speed, blend, avoid, side, bounce, drag;
  float support, hit, axis, vy0, turnX, turnZ, impact, contact;
};
static_assert(sizeof(Body) == 29 * sizeof(float));
Box boxes[MAX_COLS];
unsigned short cells[ROW * ROWS][CELL]; // [n, id0, id1, ...]
Body b;

int coord(double v, int n) {
  return v <= -1 ? 0 : v >= n-2 ? n-1 : int(v+1);
}
const unsigned short* nearby(double x, double z) {
  return cells[coord(z, ROWS) * ROW + coord(x, ROW)];
}
bool inside(const Box& c, double x, double z, double r) {
  return x+r > c.x0 && x-r < c.x1 && z+r > c.z0 && z-r < c.z1;
}
bool overlaps(const Box& c, double y) {
  return inside(c, b.x, b.z, b.r) && y+b.h > c.y0 && y < c.y1;
}

// Espaço para patas, sem queda livre, frestas inacessíveis ou obstáculos à frente.
bool walkable(double x, double z) {
  const auto ids = nearby(x,z);
  double y = b.y;
  bool floor = false;
  for (int i=1; i<=ids[0]; ++i) {
    const auto& c = boxes[ids[i]];
    if (inside(c,x,z,.0) && c.y1 >= y-.09 && c.y1 <= y+.03 && !c.barrier) floor = true;
    if (inside(c,x,z,b.r+.012) && y+.18 > c.y0 && y+.03 < c.y1) return false;
  }
  return floor;
}
void steer() {
  double x=b.dirX, z=b.dirZ;
  if (b.avoid && b.on && b.speed > 0) {
    double d = .13 + b.speed*.055;
    if (!walkable(b.x+x*d, b.z+z*d)) {
      double tx = z*b.side, tz = -x*b.side;
      if (!walkable(b.x+tx*d,b.z+tz*d)) {
        tx=-tx; tz=-tz;
        if (!walkable(b.x+tx*d,b.z+tz*d)) { tx=-x; tz=-z; }
      }
      x=b.turnX=tx; z=b.turnZ=tz;
      b.vx *= .35; b.vz *= .35;
    }
  }
  b.vx += (x*b.speed-b.vx)*b.blend;
  b.vz += (z*b.speed-b.vz)*b.blend;
}

// Testa o degrau inteiro antes de mover Y para não atravessar tampos ou lajes.
bool climb(const unsigned short* ids) {
  double top = b.y;
  for (int i=1; i<=ids[0]; ++i) {
    const auto& c=boxes[ids[i]];
    if (!overlaps(c,b.y)) continue;
    if (c.y1-double(b.y)>b.step || c.barrier) return false;
    if (c.y1>top) top=c.y1;
  }
  for (int i=1; i<=ids[0]; ++i)
    if (overlaps(boxes[ids[i]],top+EPS)) return false;
  b.y=top+EPS;
  if (b.vy<0) b.vy=0;
  return true;
}
void horizontal(bool zAxis) {
  float &p=zAxis?b.z:b.x, &v=zAxis?b.vz:b.vx;
  p += double(v)*b.dt;
  const auto ids=nearby(b.x,b.z);
  for (int i=1; i<=ids[0]; ++i) {
    const auto& c=boxes[ids[i]];
    if (!overlaps(c,b.y)) continue;
    if (b.step>0 && (b.on || b.vy<=0) && climb(ids)) break;
    double lo=zAxis?c.z0:c.x0, hi=zAxis?c.z1:c.x1;
    bool lower = p-lo < hi-p;
    p = lower ? lo-b.r-EPS : hi+b.r+EPS;
    if (lower ? v>0 : v<0) {
      if (b.kind==2) {
        double a = v<0 ? -double(v) : v;
        if (a>b.impact) b.impact=a;
        v *= -.32;
      } else v=0;
    }
    b.hit=ids[i]; b.axis=zAxis?2:1;
  }
}
void vertical() {
  double from=b.y, to=from+double(b.vy)*b.dt;
  double snap=b.on && b.vy<=0 ? double(b.step)+.001 : 0;
  const auto ids=nearby(b.x,b.z);
  int support=-1;
  double top=-100;
  for (int i=1; i<=ids[0]; ++i) {
    const auto& c=boxes[ids[i]];
    if (!inside(c,b.x,b.z,b.r)) continue;
    if (b.vy<=0 && from>=c.y1-EPS && to-snap<=c.y1+EPS && c.y1>top) {
      top=c.y1; support=ids[i];
    } else if (b.vy>0 && from+b.h<=c.y0+EPS && to+b.h>=c.y0) {
      to=double(c.y0)-b.h-EPS;
    }
  }
  b.on=0;
  if (support>=0) {
    to=top+EPS; b.support=support; b.contact=1;
    b.vy=0; b.on=1;
    if (b.kind==2) {
      double hit=-double(b.vy0);
      if (hit>b.impact) b.impact=hit;
      if (hit>.65) { b.vy=hit*b.bounce; b.on=0; }
      double drag=boxes[support].soft?7.0:b.drag;
      double f=1.0/(1.0+drag*b.dt);
      b.vx*=f; b.vz*=f;
    }
  } else if (b.vy>0 && to<from+double(b.vy)*b.dt) b.vy=0;
  b.y=to;
}
}

extern "C" {
Box* colliders() { return boxes; }
unsigned short* grid() { return cells[0]; }
Body* state() { return &b; }
int abi() { return 1; }
void step() {
  b.support=b.hit=-1;
  b.axis=b.turnX=b.turnZ=b.impact=b.contact=0;
  if (b.kind==1) steer();
  b.vy-=double(b.gravity)*b.dt;
  if (b.vy < -14) b.vy=-14;
  b.vy0=b.vy;
  horizontal(false);
  horizontal(true);
  vertical();
}
}
