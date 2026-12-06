# MediStaff asset credits and licenses

All browser assets are bundled locally; no CDN or third-party image request is necessary at runtime. Media obtained 2 December 2026. These are illustrative stock images, not portraits or records of the fictional employees in the application. Their subjects do not endorse MediStaff.

## Healthcare media

| Bundled asset | Creator and original source | Processing |
|---|---|---|
| `static/images/hero.webp` | RDNE Stock project — [Doctors and Nurses in a Hospital](https://www.pexels.com/photo/doctors-and-nurses-in-a-hospital-6129507/) | 1600 px WebP |
| `static/images/team.webp` | RDNE Stock project — [A Doctor and Nurses having Conversation](https://www.pexels.com/photo/a-doctor-and-nurses-having-conversation-6129159/) | 1600 px WebP |
| `static/images/login.webp` | RDNE Stock project — [Medical Practitioners having a Discussion](https://www.pexels.com/photo/medical-practitioners-having-a-discussion-6129646/) | 1600 px WebP |
| `static/videos/hero.mp4` | Pavel Danilyuk — [Medical Practitioners Checking the Documents while in the Hallway](https://www.pexels.com/video/medical-practitioners-checking-the-documents-while-in-the-hallway-8381612/) | First 9 seconds; 1280×720, 24 fps, H.264, silent, fast-start MP4, approximately 449 KiB |
| `static/images/video-poster.webp` | Pavel Danilyuk, same video | First frame, 1600×900 WebP |

All above media are used under the [Pexels License](https://www.pexels.com/license/), which permits website use and modification. Attribution is supplied voluntarily. Do not imply endorsement, redistribute as a stock collection, or use identifiable subjects offensively. The source project distributes these assets as integrated website media, not as a standalone stock collection.

The video is genuine live-action healthcare footage; it is not a generated pan across a photograph. No patient information is shown. Use `video-poster.webp` for the video poster and `hero.webp` for the medical-team still.

## Bundled frontend libraries

| Library | Version | Local path | License |
|---|---|---|---|
| Bootstrap | 5.3.3 | `static/vendor/bootstrap.min.css`, `bootstrap.bundle.min.js` | MIT |
| Bootstrap Icons | 1.11.3 | `static/vendor/bootstrap-icons.css`, `fonts/bootstrap-icons.woff2` | MIT |
| Lucide | 0.468.0 | `static/vendor/lucide.min.js` | ISC |
| GSAP and ScrollTrigger | 3.13.0 | `static/vendor/gsap.min.js`, `ScrollTrigger.min.js` | [GSAP Standard No Charge License](https://gsap.com/standard-license/) |
| Lenis | 1.3.1 | `static/vendor/lenis.min.js` | MIT |
| Chart.js | 4.4.8 | `static/vendor/chart.umd.min.js` | MIT |
| Lottie Web | 5.12.2 | `static/vendor/lottie.min.js` | MIT |
| Manrope variable Latin font | Fontsource distribution | `static/vendor/fonts/manrope-latin-variable.woff2` | SIL Open Font License 1.1 |

Vendor distributions were obtained from their versioned npm packages via jsDelivr. Copyright headers remain intact. Full available package license texts are under `static/vendor/licenses/`. GSAP permits this website use under its own standard license and is not MIT-licensed. The GSAP license restricts use in competing visual animation building tools; MediStaff is a healthcare staff management application.

The Manrope font can be declared with `font-family: Manrope`, `font-style: normal`, `font-weight: 200 800`, and `font-display: swap`. The font path above is relative to `static/`; CSS files in `static/css/` should use `../vendor/fonts/manrope-latin-variable.woff2`.

## Original graphics

MediStaff-specific ECG paths, workforce network illustrations, CSS medical symbols, interface mockups and fictional avatars created in this project are original project graphics. They contain no private medical information. Fictional employee identities must not be attached to recognizable stock-photo subjects; use initials or the original stylized avatars instead.
