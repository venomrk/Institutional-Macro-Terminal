/* ═══════════════════════════════════════════════════════
   TITAN × F1 — Interactive Engine
   Luxury scroll-driven experience with parallax & animations
   ═══════════════════════════════════════════════════════ */

(function () {
    'use strict';

    // ─── Particle Background ──────────────────────────────
    const canvas = document.getElementById('particleCanvas');
    const ctx = canvas.getContext('2d');
    let particles = [];
    let mouseX = 0, mouseY = 0;

    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }

    class Particle {
        constructor() {
            this.reset();
        }
        reset() {
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * canvas.height;
            this.size = Math.random() * 1.5 + 0.3;
            this.speedX = (Math.random() - 0.5) * 0.3;
            this.speedY = (Math.random() - 0.5) * 0.3;
            this.opacity = Math.random() * 0.5 + 0.1;
            this.color = Math.random() > 0.85 ? '#e50000' : '#ffffff';
        }
        update() {
            this.x += this.speedX;
            this.y += this.speedY;
            // Mouse attraction
            const dx = mouseX - this.x;
            const dy = mouseY - this.y;
            const dist = Math.sqrt(dx * dx + dy * dy);
            if (dist < 150) {
                this.x += dx * 0.002;
                this.y += dy * 0.002;
                this.opacity = Math.min(this.opacity + 0.02, 0.8);
            }
            if (this.x < 0 || this.x > canvas.width || this.y < 0 || this.y > canvas.height) {
                this.reset();
            }
        }
        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
            ctx.fillStyle = this.color;
            ctx.globalAlpha = this.opacity;
            ctx.fill();
            ctx.globalAlpha = 1;
        }
    }

    function initParticles() {
        particles = [];
        const count = Math.min(Math.floor(canvas.width * canvas.height / 8000), 150);
        for (let i = 0; i < count; i++) {
            particles.push(new Particle());
        }
    }

    function drawConnections() {
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 100) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.strokeStyle = `rgba(229, 0, 0, ${0.08 * (1 - dist / 100)})`;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();
                }
            }
        }
    }

    function animateParticles() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => {
            p.update();
            p.draw();
        });
        drawConnections();
        requestAnimationFrame(animateParticles);
    }

    resizeCanvas();
    initParticles();
    animateParticles();

    window.addEventListener('resize', () => {
        resizeCanvas();
        initParticles();
    });

    document.addEventListener('mousemove', (e) => {
        mouseX = e.clientX;
        mouseY = e.clientY;
    });

    // ─── Live Watch Hands ──────────────────────────────────
    function updateWatchHands() {
        const now = new Date();
        const h = now.getHours() % 12;
        const m = now.getMinutes();
        const s = now.getSeconds();
        const ms = now.getMilliseconds();

        const secDeg = (s + ms / 1000) * 6;
        const minDeg = (m + s / 60) * 6;
        const hourDeg = (h + m / 60) * 30;

        const hourHand = document.getElementById('hourHand');
        const minuteHand = document.getElementById('minuteHand');
        const secondHand = document.getElementById('secondHand');

        if (hourHand) hourHand.style.transform = `rotate(${hourDeg}deg)`;
        if (minuteHand) minuteHand.style.transform = `rotate(${minDeg}deg)`;
        if (secondHand) secondHand.style.transform = `rotate(${secDeg}deg)`;

        requestAnimationFrame(updateWatchHands);
    }
    updateWatchHands();

    // ─── Bezel Marks ───────────────────────────────────────
    const bezelMarks = document.querySelector('.bezel-marks');
    if (bezelMarks) {
        for (let i = 0; i < 60; i++) {
            const mark = document.createElement('div');
            mark.style.cssText = `
                position: absolute;
                top: 2px;
                left: 50%;
                width: ${i % 5 === 0 ? '2px' : '1px'};
                height: ${i % 5 === 0 ? '12px' : '6px'};
                margin-left: ${i % 5 === 0 ? '-1px' : '-0.5px'};
                background: ${i % 5 === 0 ? 'rgba(212,168,83,0.8)' : 'rgba(255,255,255,0.2)'};
                transform-origin: center 118px;
                transform: rotate(${i * 6}deg);
                border-radius: 1px;
            `;
            bezelMarks.appendChild(mark);
        }
    }

    // ─── Dial Hour Markers ─────────────────────────────────
    const dialMarkers = document.querySelector('.dial-markers');
    if (dialMarkers) {
        for (let i = 1; i <= 12; i++) {
            const marker = document.createElement('div');
            const angle = i * 30 - 90;
            const radius = 82;
            const x = Math.cos(angle * Math.PI / 180) * radius + 112;
            const y = Math.sin(angle * Math.PI / 180) * radius + 112;
            marker.style.cssText = `
                position: absolute;
                left: ${x}px;
                top: ${y}px;
                transform: translate(-50%, -50%);
                font-family: 'Orbitron', monospace;
                font-size: 0.5rem;
                font-weight: 600;
                color: rgba(255,255,255,0.6);
            `;
            marker.textContent = i;
            dialMarkers.appendChild(marker);
        }
    }

    // ─── Scroll Animations (Intersection Observer) ────────
    const observerOptions = {
        threshold: 0.15,
        rootMargin: '0px 0px -50px 0px'
    };

    const scrollObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const delay = entry.target.dataset.aosDelay || 0;
                setTimeout(() => {
                    entry.target.classList.add('visible');
                }, parseInt(delay));
            }
        });
    }, observerOptions);

    document.querySelectorAll('[data-aos]').forEach(el => {
        scrollObserver.observe(el);
    });

    // ─── Navbar Scroll Behavior ────────────────────────────
    const navbar = document.getElementById('navbar');
    let lastScroll = 0;

    window.addEventListener('scroll', () => {
        const currentScroll = window.pageYOffset;

        if (currentScroll > 80) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }

        // Active nav link
        const sections = document.querySelectorAll('.section, .hero');
        const navLinks = document.querySelectorAll('.nav-link');
        let current = '';

        sections.forEach(section => {
            const sectionTop = section.offsetTop - 120;
            if (currentScroll >= sectionTop) {
                current = section.getAttribute('id');
            }
        });

        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === `#${current}`) {
                link.classList.add('active');
            }
        });

        lastScroll = currentScroll;
    });

    // ─── Parallax Scroll Effects ───────────────────────────
    function parallaxScroll() {
        const scrollY = window.pageYOffset;

        // Hero watch parallax
        const showcase = document.getElementById('watchShowcase');
        if (showcase) {
            const heroRect = document.getElementById('hero').getBoundingClientRect();
            if (heroRect.bottom > 0) {
                const progress = Math.max(0, Math.min(1, -heroRect.top / heroRect.height));
                showcase.style.transform = `
                    translateY(${scrollY * 0.15}px)
                    rotate(${scrollY * 0.02}deg)
                    scale(${1 - progress * 0.15})
                `;
                showcase.style.opacity = 1 - progress * 0.8;
            }
        }

        // Fade hero content
        const heroContent = document.querySelector('.hero-content');
        if (heroContent) {
            const heroRect = document.getElementById('hero').getBoundingClientRect();
            if (heroRect.bottom > 0) {
                const progress = Math.max(0, Math.min(1, -heroRect.top / (heroRect.height * 0.6)));
                heroContent.style.transform = `translateY(${scrollY * 0.08}px)`;
                heroContent.style.opacity = 1 - progress;
            }
        }

        // Card hover parallax
        document.querySelectorAll('.watch-card').forEach((card, i) => {
            const rect = card.getBoundingClientRect();
            if (rect.top < window.innerHeight && rect.bottom > 0) {
                const progress = (window.innerHeight - rect.top) / (window.innerHeight + rect.height);
                const yShift = (progress - 0.5) * 20;
                card.style.transform = `translateY(${yShift}px)`;
            }
        });

        requestAnimationFrame(parallaxScroll);
    }
    parallaxScroll();

    // ─── Counter Animation ─────────────────────────────────
    const counterObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const el = entry.target;
                const target = parseInt(el.dataset.target);
                if (!target || el.classList.contains('counted')) return;
                el.classList.add('counted');
                animateCounter(el, 0, target, 2000);
            }
        });
    }, { threshold: 0.5 });

    document.querySelectorAll('.stat-value[data-target]').forEach(el => {
        counterObserver.observe(el);
    });

    function animateCounter(el, from, to, duration) {
        const start = performance.now();
        const easeOutQuart = t => 1 - Math.pow(1 - t, 4);

        function step(timestamp) {
            const elapsed = timestamp - start;
            const progress = Math.min(elapsed / duration, 1);
            const easedProgress = easeOutQuart(progress);
            const current = Math.floor(from + (to - from) * easedProgress);
            el.textContent = current.toLocaleString();
            if (progress < 1) {
                requestAnimationFrame(step);
            }
        }
        requestAnimationFrame(step);
    }

    // ─── Mobile Menu ────────────────────────────────────────
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const mobileMenu = document.getElementById('mobileMenu');

    if (mobileMenuBtn && mobileMenu) {
        mobileMenuBtn.addEventListener('click', () => {
            mobileMenu.classList.toggle('active');
            const spans = mobileMenuBtn.querySelectorAll('span');
            if (mobileMenu.classList.contains('active')) {
                spans[0].style.transform = 'rotate(45deg) translate(5px, 5px)';
                spans[1].style.opacity = '0';
                spans[2].style.transform = 'rotate(-45deg) translate(5px, -5px)';
            } else {
                spans[0].style.transform = 'none';
                spans[1].style.opacity = '1';
                spans[2].style.transform = 'none';
            }
        });

        mobileMenu.querySelectorAll('.mobile-link').forEach(link => {
            link.addEventListener('click', () => {
                mobileMenu.classList.remove('active');
                const spans = mobileMenuBtn.querySelectorAll('span');
                spans[0].style.transform = 'none';
                spans[1].style.opacity = '1';
                spans[2].style.transform = 'none';
            });
        });
    }

    // ─── Configurator ──────────────────────────────────────
    const configState = {
        model: 'gp',
        modelName: 'TITAN GP Chrono',
        basePrice: 275000,
        caseAdd: 0,
        strapAdd: 0,
        dialColor: '#0a0a0a',
        engraving: ''
    };

    const modelNames = {
        gp: 'TITAN GP Chrono',
        apex: 'TITAN Apex Tourbillon',
        podium: 'TITAN Podium GMT'
    };

    function updateConfigDisplay() {
        const total = configState.basePrice + configState.caseAdd + configState.strapAdd;
        const formatted = '₹' + total.toLocaleString('en-IN');

        const totalPriceEl = document.getElementById('totalPrice');
        const summaryModel = document.querySelector('.summary-model');
        const summaryPrice = document.querySelector('.summary-price');
        const configWatch = document.getElementById('configWatch');

        if (totalPriceEl) totalPriceEl.textContent = formatted;
        if (summaryModel) summaryModel.textContent = configState.modelName;
        if (summaryPrice) summaryPrice.textContent = formatted;
        if (configWatch) {
            configWatch.style.borderColor = configState.dialColor === '#0a0a0a'
                ? 'rgba(212,168,83,0.4)'
                : configState.dialColor;
            configWatch.style.boxShadow = `0 0 60px ${configState.dialColor}33`;
            configWatch.style.background = `radial-gradient(circle at 30% 30%, ${configState.dialColor}22, #0a0a15)`;
        }

        // Update reserve button
        const reserveBtn = document.getElementById('reserveConfigBtn');
        if (reserveBtn) {
            reserveBtn.querySelector('span').textContent = `Reserve — ₹25,000 deposit`;
        }
    }

    // Model selector
    document.querySelectorAll('#modelSelector .config-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#modelSelector .config-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            configState.model = btn.dataset.model;
            configState.basePrice = parseInt(btn.dataset.price);
            configState.modelName = modelNames[configState.model];
            updateConfigDisplay();
        });
    });

    // Case selector
    document.querySelectorAll('#caseSelector .config-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#caseSelector .config-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            configState.caseAdd = parseInt(btn.dataset.add);
            updateConfigDisplay();
        });
    });

    // Strap selector
    document.querySelectorAll('#strapSelector .config-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#strapSelector .config-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            configState.strapAdd = parseInt(btn.dataset.add);
            updateConfigDisplay();
        });
    });

    // Dial color
    document.querySelectorAll('#dialSelector .swatch').forEach(swatch => {
        swatch.addEventListener('click', () => {
            document.querySelectorAll('#dialSelector .swatch').forEach(s => s.classList.remove('active'));
            swatch.classList.add('active');
            configState.dialColor = swatch.dataset.color;
            updateConfigDisplay();
        });
    });

    // Engraving
    const engravingInput = document.getElementById('engravingInput');
    if (engravingInput) {
        engravingInput.addEventListener('input', () => {
            configState.engraving = engravingInput.value;
        });
    }

    // ─── Newsletter Form ────────────────────────────────────
    const newsletterForm = document.getElementById('newsletterForm');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const email = newsletterForm.querySelector('input').value;
            const btn = newsletterForm.querySelector('button');
            btn.textContent = 'SUBSCRIBED ✓';
            btn.style.background = '#22c55e';
            setTimeout(() => {
                btn.textContent = 'SUBSCRIBE';
                btn.style.background = '';
                newsletterForm.querySelector('input').value = '';
            }, 3000);
        });
    }

    // ─── Reserve Button Modal Effect ────────────────────────
    const reserveBtn = document.getElementById('reserveBtn');
    if (reserveBtn) {
        reserveBtn.addEventListener('click', () => {
            const configure = document.getElementById('configure');
            if (configure) {
                configure.scrollIntoView({ behavior: 'smooth' });
            }
        });
    }

    const reserveConfigBtn = document.getElementById('reserveConfigBtn');
    if (reserveConfigBtn) {
        reserveConfigBtn.addEventListener('click', () => {
            reserveConfigBtn.querySelector('span').textContent = 'RESERVATION CONFIRMED ✓';
            reserveConfigBtn.style.background = '#22c55e';
            reserveConfigBtn.style.boxShadow = '0 0 30px rgba(34,197,94,0.4)';
            setTimeout(() => {
                reserveConfigBtn.querySelector('span').textContent = 'Reserve — ₹25,000 deposit';
                reserveConfigBtn.style.background = '';
                reserveConfigBtn.style.boxShadow = '';
            }, 3000);
        });
    }

    // ─── Smooth Scroll for Nav Links ────────────────────────
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // ─── Watch Card Tilt Effect ─────────────────────────────
    document.querySelectorAll('.watch-card').forEach(card => {
        card.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;
            const centerX = rect.width / 2;
            const centerY = rect.height / 2;
            const rotateX = (y - centerY) / 20;
            const rotateY = (centerX - x) / 20;

            card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-8px)`;
        });

        card.addEventListener('mouseleave', () => {
            card.style.transform = 'perspective(1000px) rotateX(0) rotateY(0) translateY(0)';
        });
    });

    // ─── Tech Cards Stagger Reveal ──────────────────────────
    const techObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }, index * 150);
            }
        });
    }, { threshold: 0.2 });

    document.querySelectorAll('.tech-card').forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(40px)';
        card.style.transition = 'all 0.6s cubic-bezier(0.16, 1, 0.3, 1)';
        techObserver.observe(card);
    });

    // ─── Scroll Progress Bar (red line at top) ──────────────
    const progressBar = document.createElement('div');
    progressBar.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        height: 2px;
        background: linear-gradient(90deg, #e50000, #ff4d4d, #00d2ff);
        z-index: 10000;
        transition: width 0.1s;
        width: 0%;
    `;
    document.body.appendChild(progressBar);

    window.addEventListener('scroll', () => {
        const scrollTop = document.documentElement.scrollTop;
        const scrollHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
        const progress = (scrollTop / scrollHeight) * 100;
        progressBar.style.width = `${progress}%`;
    });

    // ─── Typing Effect for Hero Tag ─────────────────────────
    const heroTag = document.querySelector('.hero-tag');
    if (heroTag) {
        const originalText = heroTag.textContent.trim();
        // Already has content from HTML, add pulsing animation to the dot
        const tagDot = heroTag.querySelector('.tag-dot');
        if (tagDot) {
            tagDot.style.animationDuration = '1.5s';
        }
    }

    // ─── RPM Gauge Animation for Specs ──────────────────────
    const specObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.querySelectorAll('.spec-number').forEach((num, i) => {
                    num.style.opacity = '0';
                    num.style.transform = 'translateY(20px)';
                    num.style.transition = 'all 0.6s cubic-bezier(0.16, 1, 0.3, 1)';
                    setTimeout(() => {
                        num.style.opacity = '1';
                        num.style.transform = 'translateY(0)';
                    }, i * 200);
                });
            }
        });
    }, { threshold: 0.5 });

    document.querySelectorAll('.specs-banner').forEach(el => specObserver.observe(el));

    // ─── Cursor Glow Effect (Desktop Only) ──────────────────
    if (window.matchMedia('(min-width: 768px)').matches) {
        const glow = document.createElement('div');
        glow.style.cssText = `
            position: fixed;
            width: 300px;
            height: 300px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(229,0,0,0.06) 0%, transparent 70%);
            pointer-events: none;
            z-index: 0;
            transition: transform 0.15s ease-out;
            transform: translate(-50%, -50%);
        `;
        document.body.appendChild(glow);

        document.addEventListener('mousemove', (e) => {
            glow.style.left = e.clientX + 'px';
            glow.style.top = e.clientY + 'px';
        });
    }

    console.log('%c TITAN × F1 %c Precision Engineered ',
        'background:#e50000;color:white;padding:4px 8px;font-family:monospace;font-weight:bold;',
        'background:#0a0a0f;color:#d4a853;padding:4px 8px;font-family:monospace;'
    );

})();
