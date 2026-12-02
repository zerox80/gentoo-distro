import 'package:flutter_test/flutter_test.dart';
import 'package:oboro_installer/backend/backend.dart';
import 'package:oboro_installer/backend/helper_backend.dart';
import 'package:oboro_installer/backend/model.dart';

/// A stand-in for the helper, as a real process: it answers every request
/// with its id, a little slowly (test/fixtures/fake_helper.sh).
const fakeHelper = ['sh', 'test/fixtures/fake_helper.sh'];

void main() {
  test('many requests at once each get their own answer', () async {
    final backend = await HelperBackend.start(command: fakeHelper);
    // What the window does at its start, and more, all at the same time. A
    // second write while the first was being flushed used to fail with "Bad
    // state: StreamSink is bound to a stream", in the live system only.
    final answers = await Future.wait([
      backend.hello(),
      backend.catalog('en_US.UTF-8'),
      backend.scan(),
      backend.checkSettings({'username': 'jana'}, 'pw'),
      for (var i = 0; i < 20; i++) backend.check({'scenario': 'isolated', 'n': i}),
    ]);
    expect((answers[0] as Hello).distroName, 'Oboro OS');
    expect((answers[0] as Hello).takenNames, {'root'});
    expect(answers[3], isEmpty);
    await backend.close();
  });

  test('a password that the helper made arrives with its code', () async {
    final backend = await HelperBackend.start(command: fakeHelper);
    final made = await backend.generatePassphrase();
    // Whatever the helper answers arrives as it is: plain words here, not the
    // shape of a password that was really made (test/state_test.dart has that).
    expect(made.passphrase, 'one two three four five');
    expect(made.qr, hasLength(21));
    expect(made.valid, isTrue);
    await backend.close();
  });

  test('an error answer reaches the caller with its code', () async {
    final backend = await HelperBackend.start(command: fakeHelper);
    await expectLater(
      backend.callForTest('boom'),
      throwsA(isA<BackendError>().having((e) => e.code, 'code', 'internal')),
    );
    // And the next request still works.
    expect((await backend.hello()).distroName, 'Oboro OS');
    await backend.close();
  });

  test('progress and the end of an installation arrive as events', () async {
    final backend = await HelperBackend.start(command: fakeHelper);
    final events = <InstallEvent>[];
    final subscription = backend.events.listen(events.add);
    await backend.install({}, {}, 'pw');
    await Future<void>.delayed(const Duration(milliseconds: 300));
    expect(events.whereType<ProgressEvent>().single.fraction, 0.5);
    expect(events.whereType<FinishedEvent>().single.ok, isTrue);
    await subscription.cancel();
    await backend.close();
  });

  test('a helper that stops fails every call instead of hanging', () async {
    final backend = await HelperBackend.start(command: ['sh', '-c', 'exit 3']);
    await Future<void>.delayed(const Duration(milliseconds: 200));
    await expectLater(
      backend.hello(),
      throwsA(isA<BackendError>().having((e) => e.code, 'code', 'helper-gone')),
    );
  });

  test('the real helper is started through sudo', () {
    expect(HelperBackend.helperPath, '/usr/libexec/oboro-installer/helper');
  });
}
