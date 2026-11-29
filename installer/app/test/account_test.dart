import 'package:flutter_test/flutter_test.dart';
import 'package:oboro_installer/state/account.dart';

void main() {
  group('user name from the full name', () {
    for (final (full, user) in [
      ('Jana Müller', 'jana'),
      ('José García', 'jose'),
      ('Ærøskøbing', 'aeroskobing'),
      ('Иван Петров', 'ivan'),
      ('Юлия', 'yuliya'),
      ('Γιώργος', 'giorgos'),
      ('  max  ', 'max'),
      ('Anna-Lena Schmidt', 'anna-lena'),
      ('李小龍', ''),
      ('محمد', ''),
      ('2pac', 'pac'),
      ('', ''),
      ('Straße', 'strasse'),
    ]) {
      test('$full -> $user', () => expect(Account.usernameFrom(full), user));
    }

    test('it is never longer than 32', () {
      expect(Account.usernameFrom('a' * 50).length, 32);
    });

    test('it follows the full name until typed by hand', () {
      final a = Account()..setFullname('Jana');
      expect(a.username, 'jana');
      a.setUsername('jm');
      a.setFullname('Jana Müller');
      expect(a.username, 'jm');
      a.setUsername('');
      expect(a.username, 'jana');
      expect(a.usernameEdited, isFalse);
    });
  });

  group('the same rules as the helper', () {
    // Mirrors test_system.py: what one accepts, the other does too.
    for (final (name, ok) in [
      ('jana', true), ('j', true), ('_svc', true), ('anna-lena', true), ('a1_2-3', true),
      ('a' * 32, true), ('a' * 33, false), ('Jana', false), ('1jana', false), ('-jana', false),
      ('jana müller', false), ('jana.m', false), ('', false), ('jänä', false),
    ]) {
      test('user name "$name"', () {
        final a = Account()..setUsername(name);
        expect(a.usernameProblem(const {}) == null, ok);
      });
    }

    test('a name the system uses is taken', () {
      final a = Account()..setUsername('wheel');
      expect(a.usernameProblem({'wheel'}), 'username-taken');
    });

    for (final (name, ok) in [
      ('oboro', true), ('janas-laptop', true), ('pc1', true), ('a' * 63, true), ('a' * 64, false),
      ('-pc', false), ('pc-', false), ('PC', false), ('my pc', false), ('pc.local', false),
      ('localhost', false), ('', false),
    ]) {
      test('computer name "$name"', () {
        final a = Account()..setHostname(name);
        expect(a.hostnameProblem() == null, ok);
      });
    }

    for (final (name, ok) in [
      ('Jana Müller', true), ('', true), ('李小龍', true), ("O'Brien", true),
      ('Müller, Jana', false), ('a:b', false), ('line\nbreak', false), ('x' * 129, false),
    ]) {
      test('full name "$name"', () {
        final a = Account()..setFullname(name);
        expect(a.fullnameProblem() == null, ok);
      });
    }

    test('passwords', () {
      final a = Account();
      expect(a.passwordProblem(), 'password-empty');
      a.password = 'x';
      expect(a.passwordProblem(), 'password-mismatch');
      a.repeat = 'x';
      expect(a.passwordProblem(), isNull);
      a.password = 'a\u0000b';
      a.repeat = 'a\u0000b';
      expect(a.passwordProblem(), 'password-invalid');
    });

    test('an account is complete with a user name and matching passwords', () {
      final a = Account()
        ..setFullname('Jana Müller')
        ..password = 'p'
        ..repeat = 'p';
      expect(a.problems(const {}), isEmpty);
      a.forgetPassword();
      expect(a.problems(const {}), ['password-empty']);
    });
  });

  group('password strength', () {
    test('only a hint, growing with length and variety', () {
      expect(Account.strength(''), 0);
      expect(Account.strength('abc'), 0);
      expect(Account.strength('aaaaaaaaaaaaaaaa'), 0);
      expect(Account.strength('abcdefgh'), 1);
      expect(Account.strength('abcdefghijkl'), 2);
      expect(Account.strength('Abcdefgh1!xy'), 3);
      expect(Account.strength('ein langer satz mit worten'), 3);
    });
  });
}
