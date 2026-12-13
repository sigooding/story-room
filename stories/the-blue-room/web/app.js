/* THE BLUE ROOM — reading behaviour
   Section rail highlighting + the slow "bulb" pulse on the masthead.
   No dependencies, no network. */

(function(){
  "use strict";

  var rail = document.getElementById("rail");
  if(!rail) return;
  var links = Array.prototype.slice.call(rail.querySelectorAll("a"));
  var sections = links.map(function(a){
    var id = a.getAttribute("href").slice(1);
    return document.getElementById(id);
  }).filter(Boolean);

  if(sections.length && "IntersectionObserver" in window){
    var visible = new Map();

    var mark = function(){
      // choose the section closest to the top of the viewport that is on screen
      var best = null, bestTop = Infinity;
      visible.forEach(function(ratio, el){
        if(ratio <= 0) return;
        var t = Math.abs(el.getBoundingClientRect().top - 72);
        if(t < bestTop){ bestTop = t; best = el; }
      });
      links.forEach(function(a){ a.classList.remove("active"); });
      if(best){
        var i = sections.indexOf(best);
        if(i > -1) links[i].classList.add("active");
      }
    };

    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        visible.set(e.target, e.isIntersecting ? e.intersectionRatio : 0);
      });
      mark();
    }, { rootMargin: "-60px 0px -55% 0px", threshold: [0, 0.02, 0.1, 0.5, 1] });

    sections.forEach(function(s){ io.observe(s); });
    mark();
  }

  // keep the active chip in view in the scrolling rail
  var lastActive = null;
  setInterval(function(){
    var a = rail.querySelector("a.active");
    if(!a || a === lastActive) return;
    lastActive = a;
    var r = a.getBoundingClientRect(), rr = rail.getBoundingClientRect();
    if(r.left < rr.left || r.right > rr.right){
      rail.scrollTo({ left: a.offsetLeft - 24, behavior: "smooth" });
    }
  }, 600);

  // a quiet print affordance: cmd/ctrl+P already works; this just adds nothing
  // and keeps the file honest about what it does.
})();

/* ------------------------------------------------------------
   The tape: one audio element, a counter, and caption cues that
   are timed to the takes actually in the mix (mix.py TAKES).
   ------------------------------------------------------------ */
(function(){
  "use strict";
  var btn = document.getElementById("play");
  var counter = document.getElementById("counter");
  var now = document.getElementById("now");
  var vol = document.getElementById("vol");
  var reels = document.querySelectorAll(".reel");
  if(!btn) return;

  var audio = new Audio("the_blue_room.mp3");
  audio.preload = "metadata";
  audio.volume = 0.85;

  var cues = [
    {at: 0,   text: "Room tone · a tape begins"},
    {at: 6,   text: "The investigator · “It is wrong in ten places”"},
    {at: 33,  text: "…"},
    {at: 40,  text: "Her statement · “The living hire me. The dead don’t argue.”"},
    {at: 68,  text: "…"},
    {at: 73,  text: "Exhibit A · “I know this because of the hands”"},
    {at: 100, text: "…"},
    {at: 103, text: "Exhibit B · “the coat itself is across the road”"},
    {at: 126, text: "…"},
    {at: 129, text: "The recommendation · “Pay in full”"},
    {at: 152, text: "…"},
    {at: 154, text: "“A name that was nobody’s mistake”"},
    {at: 168, text: "…"},
    {at: 178, text: "“And I am the one who left it wrong”"},
    {at: 201, text: "End of side A"}
  ];

  function fmt(s){
    s = Math.max(0, Math.floor(s));
    return String(Math.floor(s/60)).padStart(2,"0") + ":" + String(s%60).padStart(2,"0");
  }

  function tick(){
    if(!counter) return;
    counter.textContent = fmt(audio.currentTime);
    var t = audio.currentTime, label = cues[0].text;
    for(var i=0;i<cues.length;i++){ if(t >= cues[i].at) label = cues[i].text; }
    if(now && now.textContent !== label) now.textContent = label;
    if(!audio.paused) requestAnimationFrame(tick);
  }

  btn.addEventListener("click", function(){
    if(audio.paused){
      audio.play().then(function(){
        btn.setAttribute("aria-pressed","true");
        btn.querySelector("span").textContent = "Pause";
        btn.querySelector("svg").innerHTML = '<path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/>';
        reels.forEach(function(r){ r.classList.add("spin"); });
        tick();
      }).catch(function(){
        if(now) now.textContent = "The browser refused to start the tape. Try again.";
      });
    } else {
      audio.pause();
      btn.setAttribute("aria-pressed","false");
      btn.querySelector("span").textContent = "Play";
      btn.querySelector("svg").innerHTML = '<path d="M8 5v14l11-7z" fill="currentColor"/>';
      reels.forEach(function(r){ r.classList.remove("spin"); });
      tick();
    }
  });

  audio.addEventListener("ended", function(){
    btn.setAttribute("aria-pressed","false");
    btn.querySelector("span").textContent = "Play again";
    reels.forEach(function(r){ r.classList.remove("spin"); });
  });

  if(vol){
    vol.addEventListener("input", function(){ audio.volume = Number(vol.value); });
  }

  // pause when the tab is hidden, so a reader doesn't lose their place
  document.addEventListener("visibilitychange", function(){
    if(document.hidden && !audio.paused){ btn.click(); }
  });
})();
