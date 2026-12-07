/* 轻量粒子背景：漂移 + 近邻连线，随容器尺寸自适应，离屏/隐藏时暂停 */
(function () {
  var canvas = document.getElementById('particles');
  if (!canvas || !canvas.getContext) return;

  var ctx = canvas.getContext('2d');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var LINK = 128;               // 连线距离阈值（CSS 像素）
  var SPEED = 0.20;             // 最大速度
  var DOTS = 'rgba(125, 211, 252, 0.78)';
  var LINE = '125, 211, 252';

  var W = 0, H = 0, dpr = 1, pts = [], raf = 0, running = false, visible = true;

  function spawn(atEdge) {
    var x = Math.random() * W;
    var y = Math.random() * H;
    if (atEdge) {                                  // 新粒子从边缘进入，避免凭空出现
      if (Math.random() < 0.5) { x = Math.random() < 0.5 ? 0 : W; } else { y = Math.random() < 0.5 ? 0 : H; }
    }
    return {
      x: x, y: y,
      vx: (Math.random() - 0.5) * 2 * SPEED,
      vy: (Math.random() - 0.5) * 2 * SPEED,
      r: 0.7 + Math.random() * 1.5
    };
  }

  function resize() {
    var rect = canvas.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = Math.max(1, Math.round(rect.width));
    H = Math.max(1, Math.round(rect.height));
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    var target = Math.round(Math.min(90, Math.max(24, (W * H) / 17000)));
    while (pts.length < target) pts.push(spawn(false));
    if (pts.length > target) pts.length = target;
  }

  function step() {
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < -12) p.x = W + 12;
      if (p.x > W + 12) p.x = -12;
      if (p.y < -12) p.y = H + 12;
      if (p.y > H + 12) p.y = -12;
    }
  }

  function render() {
    ctx.clearRect(0, 0, W, H);

    for (var i = 0; i < pts.length; i++) {
      var a = pts[i];
      for (var j = i + 1; j < pts.length; j++) {
        var b = pts[j];
        var dx = a.x - b.x, dy = a.y - b.y;
        var d2 = dx * dx + dy * dy;
        if (d2 > LINK * LINK) continue;
        var t = 1 - Math.sqrt(d2) / LINK;
        ctx.strokeStyle = 'rgba(' + LINE + ',' + (t * 0.17).toFixed(3) + ')';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
    }

    ctx.fillStyle = DOTS;
    for (var k = 0; k < pts.length; k++) {
      var q = pts[k];
      ctx.beginPath();
      ctx.arc(q.x, q.y, q.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function loop() {
    step();
    render();
    raf = requestAnimationFrame(loop);
  }

  function start() {
    if (running || reduce.matches || !visible) return;
    running = true;
    raf = requestAnimationFrame(loop);
  }

  function stop() {
    running = false;
    cancelAnimationFrame(raf);
  }

  resize();
  render();                       // 先画一帧静态图，首屏立刻有内容

  if (!reduce.matches) start();

  var t = 0;
  window.addEventListener('resize', function () {
    clearTimeout(t);
    t = setTimeout(function () { resize(); render(); }, 150);
  }, { passive: true });

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { stop(); } else { start(); }
  });

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      visible = entries[0].isIntersecting;
      if (visible) { start(); } else { stop(); }
    }, { threshold: 0 }).observe(canvas);
  }

  reduce.addEventListener('change', function () {
    if (reduce.matches) { stop(); render(); } else { start(); }
  });
})();