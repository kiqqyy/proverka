document.addEventListener("DOMContentLoaded", function () {
    var burger = document.querySelector(".burger");
    var nav = document.querySelector(".nav");

    if (burger && nav) {
        burger.addEventListener("click", function () {
            burger.classList.toggle("burger--active");
            nav.classList.toggle("nav--open");
            document.body.classList.toggle("page--lock");
        });
    }

    var filtersToggle = document.querySelector(".catalog__filters-toggle");
    var sidebar = document.querySelector(".sidebar");

    if (filtersToggle && sidebar) {
        filtersToggle.addEventListener("click", function () {
            sidebar.classList.toggle("sidebar--open");
        });
    }

    document.querySelectorAll(".count__btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var box = btn.closest(".count__box");
            var value = box.querySelector(".count__value");
            var n = parseInt(value.textContent, 10);

            if (btn.getAttribute("data-action") === "plus") {
                n += 1;
            }

            if (btn.getAttribute("data-action") === "minus" && n > 1) {
                n -= 1;
            }

            value.textContent = n;
        });
    });

    var thumbs = document.querySelectorAll('.gallery__thumb');
    var mainImage = document.getElementById('mainImage');

    if (thumbs.length > 0 && mainImage) {
        function changeMainImage(src, thumbElement) {
            mainImage.style.opacity = '0';
            
            setTimeout(function() {
                mainImage.src = src;
                if (thumbElement && thumbElement.alt) {
                    mainImage.alt = thumbElement.alt;
                }
                mainImage.style.opacity = '1';
            }, 200);
            
            if (thumbElement) {
                thumbs.forEach(function(thumb) {
                    thumb.classList.remove('active');
                });
                thumbElement.classList.add('active');
            }
        }

        thumbs.forEach(function(thumb) {
            thumb.addEventListener('click', function() {
                var imageSrc = this.src;
                if (this.dataset.main) {
                    imageSrc = this.dataset.main;
                }
                changeMainImage(imageSrc, this);
            });
        });

        if (thumbs.length > 0) {
            thumbs[0].classList.add('active');
        }
    }

    var colorContainers = document.querySelectorAll('.product__colors');
    
    var colorImages = {
        'Зеленый': {
            gallery: ['images/lamp-main.png', 'images/lamp1_1.png', 'images/lamp1-2.png', 'images/lamp1-3.png', 'images/lamp1-4.png'],
            tabs: 'images/product-room-green.png'
        },
        'Синий': {
            gallery: ['images/lamp-blue-main.png', 'images/lamp-blue-1.png', 'images/lamp-blue-2.png', 'images/lamp-blue-3.png', 'images/lamp-blue-4.png'],
            tabs: 'images/product-room-blue.png'
        },
        'Красный': {
            gallery: ['images/lamp-red-main.png', 'images/lamp-red-1.png', 'images/lamp-red-2.png', 'images/lamp-red-3.png', 'images/lamp-red-4.png'],
            tabs: 'images/product-room-red.png'
        }
    };
    
    colorContainers.forEach(function(container) {
        var swatches = container.querySelectorAll('.color-swatch');
        var colorNameTarget = container.dataset.colorTarget 
            ? document.querySelector(container.dataset.colorTarget) 
            : container.closest('.product__info')?.querySelector('.product__color-name');
        
        function updateActiveSwatchOutline(activeSwatch) {
            var bgColor = getComputedStyle(activeSwatch).backgroundColor;
            activeSwatch.style.outlineColor = bgColor;
        }
        
        swatches.forEach(function(swatch) {
            swatch.addEventListener('click', function() {
                swatches.forEach(function(s) {
                    s.classList.remove('color-swatch--active');
                    s.style.outlineColor = '';
                });
                this.classList.add('color-swatch--active');
                updateActiveSwatchOutline(this);
                
                var colorName = this.dataset.color || this.getAttribute('aria-label') || 'Цвет';
                if (colorNameTarget) {
                    colorNameTarget.textContent = colorName;
                }
                
                var colorData = colorImages[colorName];
                if (colorData) {
                    var mainImage = document.getElementById('mainImage');
                    if (mainImage && colorData.gallery.length > 0) {
                        mainImage.style.opacity = '0';
                        setTimeout(function() {
                            mainImage.src = colorData.gallery[0];
                            mainImage.style.opacity = '1';
                        }, 200);
                    }
                    
                    var thumbs = document.querySelectorAll('.gallery__thumb');
                    thumbs.forEach(function(thumb, index) {
                        if (colorData.gallery[index]) {
                            thumb.src = colorData.gallery[index];
                            thumb.dataset.main = colorData.gallery[index];
                        }
                    });
                    
                    if (thumbs.length > 0) {
                        thumbs.forEach(function(t) { t.classList.remove('active'); });
                        thumbs[0].classList.add('active');
                    }
                    
                    var tabsImage = document.querySelector('.tabs-image img');
                    if (tabsImage && colorData.tabs) {
                        tabsImage.style.opacity = '0';
                        setTimeout(function() {
                            tabsImage.src = colorData.tabs;
                            tabsImage.style.opacity = '1';
                        }, 200);
                    }
                }
            });
        });
        
        var activeSwatch = container.querySelector('.color-swatch--active');
        if (activeSwatch) {
            updateActiveSwatchOutline(activeSwatch);
            
            var colorName = activeSwatch.dataset.color || activeSwatch.getAttribute('aria-label') || 'Зеленый';
            var colorData = colorImages[colorName];
            if (colorData) {
                var thumbs = document.querySelectorAll('.gallery__thumb');
                thumbs.forEach(function(thumb, index) {
                    if (colorData.gallery[index]) {
                        thumb.src = colorData.gallery[index];
                        thumb.dataset.main = colorData.gallery[index];
                    }
                });
                
                var tabsImage = document.querySelector('.tabs-image img');
                if (tabsImage && colorData.tabs) {
                    tabsImage.src = colorData.tabs;
                }
            }
        }
    });
});