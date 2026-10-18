function goFullScreen(){
  var canvas = document.getElementById("canvas");
  var windowedWidth = canvas.width;
  var windowedHeight = canvas.height;
  var enteredFullscreen = false;
  var fullscreenEvents = [
    "fullscreenchange",
    "webkitfullscreenchange",
    "mozfullscreenchange",
    "MSFullscreenChange"
  ];

  function fullscreenElement() {
    return document.fullscreenElement
      || document.webkitFullscreenElement
      || document.mozFullScreenElement
      || document.msFullscreenElement;
  }

  function viewportSize() {
    return {
      width: window.innerWidth
        || document.documentElement.clientWidth
        || document.body.clientWidth,
      height: window.innerHeight
        || document.documentElement.clientHeight
        || document.body.clientHeight
    };
  }

  function removeFullscreenListeners() {
    fullscreenEvents.forEach(function(eventName) {
      document.removeEventListener(eventName, updateCanvasSize);
    });
    window.removeEventListener("resize", updateCanvasSize);
  }

  function updateCanvasSize() {
    if (fullscreenElement()) {
      enteredFullscreen = true;
      var size = viewportSize();
      Module.setCanvasSize(size.width, size.height);
    } else if (enteredFullscreen) {
      Module.setCanvasSize(windowedWidth, windowedHeight);
      removeFullscreenListeners();
    }
  }

  fullscreenEvents.forEach(function(eventName) {
    document.addEventListener(eventName, updateCanvasSize);
  });
  window.addEventListener("resize", updateCanvasSize);
  Module.requestFullscreen(false, true);
}
