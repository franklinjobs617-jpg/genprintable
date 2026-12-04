// Rebuild from the repository root with Tailwind CSS 3.4.17:
// npx tailwindcss@3.4.17 -c scripts/tracing-tailwind.cjs -o styles/tracing-layout.css --minify
module.exports = {
            content: ["./tools/tracing-generator.html"],
            darkMode: 'class',
            theme: {
                extend: {
                    fontFamily: {
                        display: ['Outfit', 'sans-serif'],
                        sans: ['Plus Jakarta Sans', 'sans-serif'],
                    },
                    colors: {
                        brand: { 50: '#ecfdf5', 100: '#d1fae5', 200: '#a7f3d0', 400: '#34d399', 500: '#10b981', 600: '#059669', 700: '#047857', 900: '#064e3b' },
                        paper: { 50: '#fafaf9', 100: '#f5f5f4', 200: '#e7e5e4', 800: '#292524', 900: '#1c1917' }
                    },
                    boxShadow: {
                        'paper': '0 20px 60px -12px rgba(0, 0, 0, 0.25)',
                        'drawer': '0 -10px 40px -10px rgba(0,0,0,0.1)'
                    }
                }
            }
        }
