---
name: flutter-video-clipper
description: Flutter mobile app untuk video clipping — TikTok Reels style dengan trim, text overlay, dan export
category: mobile-development
---

# Flutter Video Clipper — TikTok Reels Mobile App

## Concept & Vision

Mobile app untuk membuat konten TikTok Reels — video trimming, text overlay, dan export langsung. Tech stack: **Flutter + FFmpeg + Riverpod**. Clean Architecture dengan fokus pada UX yang smooth seperti CapCut tapi sederhana.

---

## Tech Stack

| Layer | Teknologi |
|-------|-----------|
| **UI Framework** | Flutter 3.x |
| **State Management** | Riverpod (atau flutter_riverpod) |
| **Video Processing** | ffmpeg_kit_flutter |
| **Video Player** | video_player + chewie |
| **Timeline UI** | Custom scrollable widget |
| **Audio** | just_audio (untuk BGM/voiceover) |
| **Export** | FFmpeg encode ke MP4 H.264 |

---

## Package Dependencies

```yaml
dependencies:
  flutter:
    sdk: flutter
  flutter_riverpod: ^2.4.9
  riverpod_annotation: ^2.3.3
  ffmpeg_kit_flutter_full: ^6.0.3
  video_player: ^2.8.2
  chewie: ^1.7.5
  image_picker: ^1.0.7
  path_provider: ^2.1.2
  permission_handler: ^11.3.0
  uuid: ^4.3.3
  freezed_annotation: ^2.4.1
  json_annotation: ^4.8.1

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^3.0.1
  riverpod_generator: ^2.3.9
  build_runner: ^2.4.8
  freezed: ^2.4.6
  json_serializable: ^6.7.1
```

---

## Project Structure (Clean Architecture)

```
lib/
├── main.dart
├── app.dart
│
├── core/
│   ├── constants/
│   │   ├── app_colors.dart
│   │   ├── app_typography.dart
│   │   └── app_spacing.dart
│   ├── theme/
│   │   └── app_theme.dart
│   ├── utils/
│   │   ├── ffmpeg_utils.dart
│   │   └── file_utils.dart
│   └── errors/
│       └── failures.dart
│
├── features/
│   └── video_editor/
│       ├── data/
│       │   ├── models/
│       │   │   ├── video_project_model.dart
│       │   │   ├── clip_model.dart
│       │   │   └── text_overlay_model.dart
│       │   ├── repositories/
│       │   │   └── video_editor_repository_impl.dart
│       │   └── datasources/
│       │       └── ffmpeg_datasource.dart
│       │
│       ├── domain/
│       │   ├── entities/
│       │   │   ├── video_project.dart
│       │   │   ├── clip.dart
│       │   │   └── text_overlay.dart
│       │   ├── repositories/
│       │   │   └── video_editor_repository.dart
│       │   └── usecases/
│       │       ├── trim_video.dart
│       │       ├── add_text_overlay.dart
│       │       ├── merge_clips.dart
│       │       └── export_video.dart
│       │
│       └── presentation/
│           ├── providers/
│           │   ├── editor_provider.dart
│           │   ├── timeline_provider.dart
│           │   └── export_provider.dart
│           ├── screens/
│           │   ├── home_screen.dart
│           │   ├── editor_screen.dart
│           │   └── export_screen.dart
│           └── widgets/
│               ├── video_preview.dart
│               ├── timeline/
│               │   ├── timeline_widget.dart
│               │   ├── clip_thumbnail.dart
│               │   └── trim_handle.dart
│               ├── text_overlay/
│               │   ├── text_overlay_widget.dart
│               │   └── text_input_dialog.dart
│               └── common/
│                   ├── loading_overlay.dart
│                   └── progress_bar.dart
```

---

## Core Features

### 1. Video Import
- Pick dari gallery (image_picker)
- Support format: MP4, MOV, AVI
- Max duration: 10 menit (configurable)

### 2. AI-Powered Viral Clip Detection (Highlight Finder)
Fitur utama: upload 1 video panjang → AI会自动分析 → tampilkan bagian2 yang potensial viral (highlight reel).

#### Concept
User kasih 1 video → app 自动 分析 scene changes, audio peaks, facial expressions, motion intensity → keluarin list "highlight segments" dengan confidence score → user pilih mau keep segment yang mana → auto clip.

#### Tech Stack untuk AI Detection
| Component | Teknologi |
|-----------|-----------|
| **Video Analysis** | FFmpeg frame extraction + TensorFlow Lite |
| **Audio Analysis** | FFmpeg audio waveform + soundfile library |
| **Motion Detection** | OpenCV port ke Flutter atau native plugin |
| **ML Inference** | TensorFlow Lite (.tflite model) on-device |
| **Face/Emotion** | Google ML Kit atau TensorFlow Lite Face Detection |

#### Packages untuk AI Features
```yaml
dependencies:
  # Video & Audio Analysis
  ffmpeg_kit_flutter_full: ^6.0.3
  audio_waveforms: ^1.0.5        # Audio waveform extraction
  soundfile: ^0.2.1              # Audio analysis

  # ML/AI (On-device)
  tflite_flutter: ^4.0.0         # TensorFlow Lite inference
  google_mlkit_face_detection: ^0.9.0  # Face detection
  google_mlkit_pose_detection: ^0.11.0  # Pose/keypoint detection

  # Image processing for frame analysis
  image: ^4.1.7
  tensorlite: ^2.0.0            # Alternative TFLite wrapper
```

#### Analysis Pipeline

```
Video Input
    │
    ▼
┌─────────────────────────────────────────┐
│  1. FRAME EXTRACTION                    │
│     - Extract frames every N seconds    │
│     - Use FFmpeg: ffmpeg -i input.mp4   │
│       -vf "fps=1" frames/%d.jpg          │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  2. AUDIO ANALYSIS                      │
│     - Extract audio waveform            │
│     - Detect: laughter, music drops,     │
│       speech peaks, sudden silences      │
│     - FFmpeg: -af "astats"              │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  3. MOTION INTENSITY                    │
│     - Compare consecutive frames        │
│     - Calculate pixel diff (MPEG/PCA)   │
│     - High motion = potentially exciting│
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  4. FACE/EMOTION DETECTION (optional)    │
│     - Detect faces per frame            │
│     - Analyze expression (happy/surprise)│
│     - ML Kit or TFLite FaceNet          │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  5. SCENE CHANGE DETECTION              │
│     - Detect shot boundaries            │
│     - Use FFmpeg: scene detection filter │
│     - ffmpeg -i input -vf "select='gt(scene,0.3)',metadata=print"  │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  6. HIGHLIGHT SCORING                   │
│     Combine signals → score per segment │
│     - Audio peaks: +30%                 │
│     - Motion spikes: +25%              │
│     - Scene changes: +20%              │
│     - Face detected: +15%              │
│     - Fast cuts: +10%                  │
└─────────────────┬───────────────────────┘
                  │
                  ▼
        List<HighlightSegment>
        - startTime
        - endTime
        - score (0-100)
        - reason: ["audio_peak", "motion_spike", ...]
```

#### Highlight Segment Model
```dart
class HighlightSegment {
  final Duration startTime;
  final Duration endTime;
  final double score;           // 0.0 - 100.0
  final List<String> reasons;   // ["audio_peak", "face_detected"]
  final String? thumbnailPath;  // Generated thumbnail
  final bool isSelected;        // User selection state
}
```

#### Scoring Algorithm (Pseudo-code)
```dart
double calculateHighlightScore({
  required double audioPeakScore,    // 0-1
  required double motionScore,       // 0-1
  required double sceneChangeScore,  // 0-1
  required bool faceDetected,
  required int cutFrequency,         // cuts per second
}) {
  double score = 0.0;

  // Audio peaks (music drops, laughter, speech loudness)
  score += audioPeakScore * 0.30;

  // Motion intensity (camera shake, fast movement)
  score += motionScore * 0.25;

  // Scene changes (interesting cuts/transitions)
  score += sceneChangeScore * 0.20;

  // Face presence (personal connection)
  if (faceDetected) score += 0.15;

  // Cut frequency (fast editing = engaging)
  score += (cutFrequency.clamp(0, 5) / 5) * 0.10;

  return (score * 100).clamp(0, 100);
}
```

#### UI Flow untuk Highlight Detection
```
┌─────────────────────────────────────────┐
│           HOME SCREEN                   │
│  ┌─────────────────────────────────┐   │
│  │   [Upload Video Button]          │   │
│  └─────────────────────────────────┘   │
└─────────────────┬───────────────────────┘
                  │
                  ▼ (User picks video)
┌─────────────────────────────────────────┐
│        ANALYZING SCREEN                 │
│  ┌─────────────────────────────────┐   │
│  │   🎬 Extracting frames...  34%  │   │
│  │   🔊 Analyzing audio...    67%  │   │
│  │   🎯 Detecting highlights... 89% │   │
│  └─────────────────────────────────┘   │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│        HIGHLIGHT RESULTS SCREEN         │
│  ┌─────────────────────────────────┐   │
│  │ Segment 1 [00:12 - 00:18]       │   │
│  │ Score: 87% 🔥🔥🔥               │   │
│  │ Reasons: 🎵 music drop, 😊 face │   │
│  │ [▶ Preview] [✓ Select]          │   │
│  └─────────────────────────────────┘   │
│  ┌─────────────────────────────────┐   │
│  │ Segment 2 [00:45 - 00:52]       │   │
│  │ Score: 72% 🔥🔥                 │   │
│  │ Reasons: 💥 motion spike        │   │
│  │ [▶ Preview] [✓ Select]          │   │
│  └─────────────────────────────────┘   │
│  ... more segments ...                 │
│                                         │
│  [Clip Selected: 2 segments, 13s total] │
│  [Continue to Editor →]                 │
└─────────────────────────────────────────┘
```

#### FFmpeg Commands untuk Analysis

```bash
# Extract frames at 1 FPS for analysis
ffmpeg -i input.mp4 -vf "fps=1" /tmp/frames/frame_%04d.jpg

# Audio waveform extraction
ffmpeg -i input.mp4 -ac 1 -filter:a "showwavespic=s=1920x1080" audio_waveform.png

# Audio statistics (peaks detection)
ffmpeg -i input.mp4 -af "astats=metadata=1:reset=1" -f null -

# Scene change detection
ffmpeg -i input.mp4 -vf "select='gt(scene,0.4)',showinfo" -f null -

# Motion detection (frame differencing)
ffmpeg -i input.mp4 -vf "mpdecimate,setpts=N/FRAME_RATE/TB" -f null -

# Cut frequency analysis
ffmpeg -i input.mp4 -vf "select='eq(n,0)+gt(scene,0.3)+gt(scene,0.6)+gt(scene,0.9)',showinfo" -f null -
```

#### On-Device ML Models (TFLite)

Pre-trained models yang bisa dipake:
1. **Face Detection**: [MediaPipe Face Detection](https://developers.google.com/mediapipe/solutions/vision/face_detector) → .tflite
2. **Pose Detection**: [MoveNet](https://www.tensorflow.org/lite/models/pose_estimation/overview) → untuk action/activity detection
3. **Emotion Recognition**: [FERLite](https://github.com/ferLite/FERLite) atau custom trained model

Download model ke `assets/models/`:
```
assets/
├── models/
│   ├── face_detection_model.tflite
│   ├── pose_detection_model.tflite
│   └── emotion_model.tflite
```

#### API Option (Alternatif Cloud-based)

Kalau on-device terlalu berat, bisa pakai cloud API:
```dart
// Option 1: OpenAI GPT-4 Vision API
// Upload frames → GPT-4 analyze → return highlight timestamps

// Option 2: Google Vertex AI Video Intelligence
// scene change detection, shot detection

// Option 3: Custom ML service via Firebase/Cloud Run
```

#### Pitfalls - AI Detection

1. **Performance**: Frame extraction itu berat — use isolate (compute()) atau background isolate
2. **Memory**: Jangan load semua frames sekaligus — process in batches of 30-60 frames
3. **Battery**: Video analysis drain battery — show warning, optimize with smaller resolution for analysis
4. **False positives**: AI detection nggak sempurna — always let user review and adjust
5. **Thumbnail generation**: Cache highlight thumbnails, regenerate only if video changes
6. **Audio sync**: timestamps dari audio analysis harus sync dengan video timeline

#### Verification - AI Detection

```dart
// Test full pipeline
Future<void> testHighlightDetection(String videoPath) async {
  // 1. Extract 1 frame per second
  await FFmpegKit.execute(
    '-i $videoPath -vf "fps=1" /tmp/frames/frame_%04d.jpg'
  );

  // 2. Analyze with ML
  final segments = await highlightAnalyzer.analyze(videoPath);

  // 3. Verify results
  print('Found ${segments.length} highlights');
  for (final s in segments) {
    print('${s.startTime} - ${s.endTime}: ${s.score}%');
  }
}
```

---

### 4. Video Trim/Cut
- Drag handle di timeline untuk set start/end
- Preview real-time saat dragging
- Visual thumbnail strip di timeline

### 3. Text Overlay
- Add text dengan font, size, color, position
- Drag to reposition
- Text animation: fade, slide, scale
- Max 3 text overlay per project

### 5. Timeline Editor
- Horizontal scrollable timeline
- Pinch to zoom (zoom level: 1x-4x)
- Clip indicators dengan thumbnail preview
- Playhead indicator

### 6. Export
- Output: MP4 H.264, 1080x1920 (9:16 portrait)
- Progress indicator
- Share langsung ke TikTok/instagram/Gallery

---

## Development Phases

### Phase 1: Project Setup
```
- [ ] Create Flutter project
- [ ] Add dependencies to pubspec.yaml
- [ ] Setup Clean Architecture folder structure
- [ ] Configure Android permissions (camera, storage)
- [ ] Configure iOS permissions (NSPhotoLibraryUsageDescription)
- [ ] Test FFmpeg kit integration (ffmpeg -version)
```

### Phase 2: Video Player & Timeline UI
```
- [ ] Video player dengan chewie
- [ ] Basic timeline widget dengan thumbnail strip
- [ ] Trim handles (draggable start/end)
- [ ] Playhead synchronization dengan video position
- [ ] Pinch-to-zoom timeline
```

### Phase 3: Video Processing (FFmpeg)
```
- [ ] Trim video using FFmpeg
- [ ] Add text overlay using drawtext filter
- [ ] Merge clips (concat)
- [ ] Export with progress callback
- [ ] Handle FFmpeg errors gracefully
```

### Phase 4: State Management
```
- [ ] Riverpod providers untuk editor state
- [ ] Editor state: currentProject, clips, textOverlays
- [ ] Timeline state: zoom, scrollPosition, selectedClip
- [ ] Export state: progress, status, outputPath
```

### Phase 5: Polish & Export
```
- [ ] Export progress UI
- [ ] Share sheet integration
- [ ] Save to gallery
- [ ] Error handling & retry logic
```

---

## FFmpeg Commands Reference

### Trim Video
```bash
ffmpeg -i input.mp4 -ss 00:00:05 -to 00:00:10 -c copy output.mp4
```
Atau dengan re-encode untuk akurat:
```bash
ffmpeg -i input.mp4 -ss 00:00:05 -to 00:00:10 -c:v libx264 -c:a aac output.mp4
```

### Add Text Overlay
```bash
ffmpeg -i input.mp4 -vf "drawtext=text='Hello':fontsize=48:fontcolor=white:x=100:y=100" output.mp4
```

### Text dengan Font Custom
```bash
ffmpeg -i input.mp4 -vf "drawtext=text='Hello':fontsize=48:fontcolor=white:fontfile=/path/to/font.ttf:x=100:y=100:enable='between(t,1,3)'" output.mp4
```

### Merge/Gabung Clips
```bash
# Buat filelist.txt dulu:
# file 'clip1.mp4'
# file 'clip2.mp4'

ffmpeg -f concat -safe 0 -i filelist.txt -c copy output.mp4
```

### Export Portrait (9:16)
```bash
ffmpeg -i input.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2" output.mp4
```

### Export dengan Progress
```bash
ffmpeg -i input.mp4 -progress/proc/fd/1 ... output.mp4
```

---

## Pitfalls & Gotchas

### FFmpeg Kit Flutter
1. **Package variant**: Use `ffmpeg_kit_flutter_full` untuk awal (lebih besar package tapi lebih reliable). Bisa di-optimize nanti dengan `ffmpeg_kit_flutter_gpl` atau `ffmpeg_kit_flutter_min` sesuai kebutuhan.

2. **Android ProGuard**: Tambahkan ini di `android/app/build.gradle`:
   ```
   -keep class com.arthenica.ffmpegkit.** { *; }
   ```

3. **iOS Privacy**: Wajib tambahin di `Info.plist`:
   ```xml
   <key>NSPhotoLibraryUsageDescription</key>
   <string>We need access to your photo library to import videos</string>
   <key>NSPhotoLibraryAddUsageDescription</key>
   <string>We need access to save edited videos to your gallery</string>
   ```

4. **Threading**: FFmpeg operations dijalankan di isolate terpisah, jangan di main isolate.

### Video Player
1. **Controller lifecycle**: Dispose video controller di `dispose()`.
2. **Memory**: Jangan load semua clip thumbnail sekaligus — use `ListView.builder` dengan caching.
3. **Orientation**: Lock ke portrait mode di `AndroidManifest.xml` dan `Info.plist`.

### Timeline UI
1. **Performance**: Gunakan `RepaintBoundary` untuk timeline widget.
2. **Thumbnail generation**: Generate dari FFmpeg — simpan ke cache, jangan regenerate setiap render.
3. **Gesture conflicts**: Gunakan `GestureDetector` dengan `HitTestBehavior.translucent` untuk timeline interactions.

### Text Overlay
1. **Font embedding**: FFmpeg drawtext butuh font file path. Embed font di assets atau use system font.
2. **Positioning**: Koordinat di drawtext itu literal pixel, jadi harus hitung scale factor.

---

## Verification Steps

### Test FFmpeg Integration
```dart
import 'package:ffmpeg_kit_flutter_full/ffmpeg_kit.dart';

Future<void> testFFmpeg() async {
  final session = await FFmpegKit.execute('-version');
  final output = await session.getOutput();
  print(output); // Should print FFmpeg version
}
```

### Test Video Import
```dart
import 'package:image_picker/image_picker.dart';

Future<void> pickVideo() async {
  final picker = ImagePicker();
  final video = await picker.pickVideo(source: ImageSource.gallery);
  print(video.path);
}
```

### Test Export Pipeline
1. Pick video → Load ke editor → Trim 5 detik → Export → Check output file exists

---

## Resources

- [FFmpeg Kit Flutter](https://github.com/arthenica/ffmpeg-kit)
- [Riverpod Flutter](https://riverpod.dev/)
- [Chewie Video Player](https://github.com/brianegan/chewie)
- [FFmpeg Commands Cheatsheet](./ffmpeg_commands.md)
