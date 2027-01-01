import 'package:flutter/material.dart';

import '../widgets/nature_background.dart';

/// Animated nature-themed splash screen shown when CropCast opens.
class SplashScreen extends StatefulWidget {
  final String lang;

  const SplashScreen({super.key, this.lang = 'en'});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _intro;
  late final Animation<double> _logoScale;
  late final Animation<double> _fadeIn;
  late final Animation<Offset> _slideUp;

  @override
  void initState() {
    super.initState();
    _intro = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1100),
    )..forward();

    _logoScale = CurvedAnimation(
      parent: _intro,
      curve: Curves.easeOutBack,
    );
    _fadeIn = CurvedAnimation(
      parent: _intro,
      curve: Curves.easeOut,
    );
    _slideUp = Tween<Offset>(
      begin: const Offset(0, 0.25),
      end: Offset.zero,
    ).animate(CurvedAnimation(
      parent: _intro,
      curve: Curves.easeOutCubic,
    ));
  }

  @override
  void dispose() {
    _intro.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isHi = widget.lang == 'hi';
    return Scaffold(
      body: NatureBackground(
        darkTheme: true,
        child: SafeArea(
          child: Center(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 28),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  ScaleTransition(
                    scale: _logoScale,
                    child: const CropCastLogoMark(size: 92),
                  ),
                  const SizedBox(height: 22),
                  FadeTransition(
                    opacity: _fadeIn,
                    child: SlideTransition(
                      position: _slideUp,
                      child: Column(
                        children: [
                          const Text(
                            'CropCast',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 34,
                              fontWeight: FontWeight.w800,
                              letterSpacing: -0.5,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            isHi
                                ? 'खेत की फ़ोटो और मौसम से साफ़ सलाह'
                                : 'Smart crop advice from photo & forecast',
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              color: Color(0xFFE6F4E8),
                              fontSize: 15,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                          const SizedBox(height: 36),
                          const SizedBox(
                            width: 28,
                            height: 28,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.6,
                              color: Color(0xFFF6D57A),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
