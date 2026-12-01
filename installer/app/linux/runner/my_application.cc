#include "my_application.h"

#include <flutter_linux/flutter_linux.h>
#include <glib-unix.h>
#include <signal.h>
#include <string.h>

#include "flutter/generated_plugin_registrant.h"

// The installer's window. Flutter draws all of it, the close button too: the
// window has no title bar and no decoration of GTK's. Next to Flutter's view
// nothing GTK draws reaches the screen (a title bar there came out as a black
// strip, and window buttons floating over the view did not show at all).
//
// The window talks to Dart over the channel "org.oboro.Installer/window":
//   setClosable(bool)  whether Alt+F4 or the dock's Quit may close it (not
//                      while installing; a refused close is reported back
//                      as "closeRefused")
//   setTitle(string)   the title the dock and the window switcher show
//   minimize()         get out of the way, for trying the live system; the
//                      installer's launcher in the dock brings it back
//   close()            close it
//
// The window always fills the screen below the top bar: it starts maximised,
// and goes back to it whenever something takes it out (a keyboard shortcut,
// say), unless it was minimised. Not full screen, so that the top bar's
// network, sound and power menus stay at hand.
//
// The dock (GDX Dock) is switched off while the window is shown, and on again
// when "Try the live system" minimises the window and when it closes; GNOME's
// own top bar, which the dock otherwise takes the place of, is there
// meanwhile. Only a dock that was on when the window opened is touched.
// Minimised, the window leaves the live system its dock, whose launcher
// raises the window again, maximised and as it was left; the dock then goes
// again.

struct _MyApplication {
  GtkApplication parent_instance;
  char** dart_entrypoint_arguments;
  GtkWindow* window;
  FlMethodChannel* channel;
  gboolean closable;
  gboolean dock;         // the dock was on when the window opened
  gboolean dock_hidden;  // the window has switched it off
};

G_DEFINE_TYPE(MyApplication, my_application, GTK_TYPE_APPLICATION)

// --- the dock -----------------------------------------------------------------
// Switched through GNOME Shell's extension interface, as Extensions and
// gnome-extensions do. That changes the user's list of enabled extensions,
// which is why the window puts it back as it found it.
static const char kDock[] = "gdx-dock@zerox80.github.io";

static GVariant* call_extensions(MyApplication* self, const char* method, const GVariantType* reply_type) {
  GDBusConnection* bus = g_application_get_dbus_connection(G_APPLICATION(self));
  if (bus == nullptr) return nullptr;
  g_autoptr(GError) error = nullptr;
  GVariant* reply = g_dbus_connection_call_sync(bus, "org.gnome.Shell", "/org/gnome/Shell",
                                                "org.gnome.Shell.Extensions", method, g_variant_new("(s)", kDock),
                                                reply_type, G_DBUS_CALL_FLAGS_NO_AUTO_START, 3000, nullptr, &error);
  if (reply == nullptr) g_warning("%s %s: %s", method, kDock, error->message);
  return reply;
}

// Whether the dock runs: GNOME Shell reports state 1 (ACTIVE) for it.
static gboolean dock_running(MyApplication* self) {
  g_autoptr(GVariant) reply = call_extensions(self, "GetExtensionInfo", G_VARIANT_TYPE("(a{sv})"));
  if (reply == nullptr) return FALSE;
  g_autoptr(GVariant) info = g_variant_get_child_value(reply, 0);
  gdouble state = 0;
  return g_variant_lookup(info, "state", "d", &state) && state == 1;
}

static void show_dock(MyApplication* self, gboolean shown) {
  if (!self->dock || self->dock_hidden == !shown) return;
  g_autoptr(GVariant) reply =
      call_extensions(self, shown ? "EnableExtension" : "DisableExtension", G_VARIANT_TYPE("(b)"));
  if (reply != nullptr) self->dock_hidden = !shown;
}

// Ended from outside (the session closing, kill, Ctrl+C): the dock is given
// back, and the window then ends as it always did on that signal.
static gboolean terminate_cb(gpointer user_data) {
  const int signum = GPOINTER_TO_INT(user_data);
  GApplication* application = g_application_get_default();
  if (application != nullptr) show_dock(MY_APPLICATION(application), TRUE);
  signal(signum, SIG_DFL);
  raise(signum);
  return G_SOURCE_REMOVE;
}

// Whether the desktop is dark, for the colour the view shows before Flutter's
// first frame (kept in step with OboroColors in lib/ui/theme.dart).
static gboolean prefers_dark() {
  GSettingsSchemaSource* source = g_settings_schema_source_get_default();
  g_autoptr(GSettingsSchema) schema =
      source ? g_settings_schema_source_lookup(source, "org.gnome.desktop.interface", TRUE) : nullptr;
  if (schema == nullptr || !g_settings_schema_has_key(schema, "color-scheme")) return FALSE;
  g_autoptr(GSettings) settings = g_settings_new("org.gnome.desktop.interface");
  g_autofree gchar* scheme = g_settings_get_string(settings, "color-scheme");
  return g_strcmp0(scheme, "prefer-dark") == 0;
}

static gboolean window_state_cb(GtkWidget* widget, GdkEventWindowState* event, gpointer user_data) {
  const GdkWindowState state = event->new_window_state;
  if (state & GDK_WINDOW_STATE_FULLSCREEN) {
    gtk_window_unfullscreen(GTK_WINDOW(widget));
  } else if (!(state & GDK_WINDOW_STATE_MAXIMIZED) && !(state & GDK_WINDOW_STATE_ICONIFIED)) {
    gtk_window_maximize(GTK_WINDOW(widget));
  }
  return FALSE;
}

// Back after "Try the live system" (the dock's launcher, the overview,
// Alt+Tab): the dock goes again. GTK on Wayland is not told when a window is
// minimised or comes back, but a window that comes back gets the focus.
static gboolean focus_in_cb(GtkWidget* widget, GdkEventFocus* event, gpointer user_data) {
  show_dock(MY_APPLICATION(user_data), FALSE);
  return FALSE;
}

static gboolean delete_event_cb(GtkWidget* widget, GdkEvent* event, gpointer user_data) {
  MyApplication* self = MY_APPLICATION(user_data);
  if (self->closable) return FALSE;
  if (self->channel != nullptr) {
    fl_method_channel_invoke_method(self->channel, "closeRefused", nullptr, nullptr, nullptr, nullptr);
  }
  return TRUE;  // refused: an installation is running
}

static void method_call_cb(FlMethodChannel* channel, FlMethodCall* call, gpointer user_data) {
  MyApplication* self = MY_APPLICATION(user_data);
  const gchar* method = fl_method_call_get_name(call);
  FlValue* args = fl_method_call_get_args(call);
  g_autoptr(FlMethodResponse) response = nullptr;

  if (strcmp(method, "setClosable") == 0 && args != nullptr && fl_value_get_type(args) == FL_VALUE_TYPE_BOOL) {
    self->closable = fl_value_get_bool(args);
    gtk_window_set_deletable(self->window, self->closable);
    response = FL_METHOD_RESPONSE(fl_method_success_response_new(nullptr));
  } else if (strcmp(method, "setTitle") == 0 && args != nullptr &&
             fl_value_get_type(args) == FL_VALUE_TYPE_STRING) {
    gtk_window_set_title(self->window, fl_value_get_string(args));
    response = FL_METHOD_RESPONSE(fl_method_success_response_new(nullptr));
  } else if (strcmp(method, "minimize") == 0) {
    gtk_window_iconify(self->window);
    gdk_display_flush(gtk_widget_get_display(GTK_WIDGET(self->window)));
    show_dock(self, TRUE);
    response = FL_METHOD_RESPONSE(fl_method_success_response_new(nullptr));
  } else if (strcmp(method, "close") == 0) {
    self->closable = TRUE;
    gtk_window_close(self->window);
    response = FL_METHOD_RESPONSE(fl_method_success_response_new(nullptr));
  } else {
    response = FL_METHOD_RESPONSE(fl_method_not_implemented_response_new());
  }
  fl_method_call_respond(call, response, nullptr);
}

// Called when first Flutter frame received.
static void first_frame_cb(MyApplication* self, FlView* view) {
  gtk_widget_show(gtk_widget_get_toplevel(GTK_WIDGET(view)));
}

// The window's first size: roomy, but never larger than the screen
// (a laptop with 1366x768, a virtual machine with 1024x768).
static void default_size(GtkWindow* window, int* width, int* height) {
  *width = 1120;
  *height = 760;
  GdkDisplay* display = gdk_display_get_default();
  GdkMonitor* monitor = display ? gdk_display_get_primary_monitor(display) : nullptr;
  if (monitor == nullptr && display != nullptr && gdk_display_get_n_monitors(display) > 0) {
    monitor = gdk_display_get_monitor(display, 0);
  }
  if (monitor != nullptr) {
    GdkRectangle area;
    gdk_monitor_get_workarea(monitor, &area);
    if (area.width > 0) *width = MIN(*width, area.width - 48);
    if (area.height > 0) *height = MIN(*height, area.height - 48);
  }
}

// Implements GApplication::activate.
static void my_application_activate(GApplication* application) {
  MyApplication* self = MY_APPLICATION(application);

  // A second start of the installer raises the window that is open already.
  if (self->window != nullptr) {
    gtk_window_present(self->window);
    return;
  }

  // The dock goes before the window is first shown, so that the window
  // appears at its full size.
  self->dock = dock_running(self);
  show_dock(self, FALSE);

  GtkWindow* window = GTK_WINDOW(gtk_application_window_new(GTK_APPLICATION(application)));
  self->window = window;
  self->closable = TRUE;

  // No title bar, no shadow, no rounded corners: the window is maximised
  // anyway, and Flutter draws its close button (lib/ui/shell.dart).
  gtk_window_set_decorated(window, FALSE);

  int width, height;
  default_size(window, &width, &height);
  gtk_window_set_default_size(window, width, height);
  gtk_window_set_title(window, "Install Oboro OS");
  gtk_window_set_icon_name(window, "system-software-install");
  g_signal_connect(window, "delete-event", G_CALLBACK(delete_event_cb), self);
  g_signal_connect(window, "window-state-event", G_CALLBACK(window_state_cb), self);
  g_signal_connect(window, "focus-in-event", G_CALLBACK(focus_in_cb), self);
  gtk_window_maximize(window);

  g_autoptr(FlDartProject) project = fl_dart_project_new();
  fl_dart_project_set_dart_entrypoint_arguments(project, self->dart_entrypoint_arguments);

  FlView* view = fl_view_new(project);
  GdkRGBA background_color;
  gdk_rgba_parse(&background_color, prefers_dark() ? "#17161D" : "#F7F6FB");
  fl_view_set_background_color(view, &background_color);
  gtk_widget_set_size_request(GTK_WIDGET(view), 720, 540);
  gtk_widget_show(GTK_WIDGET(view));
  gtk_container_add(GTK_CONTAINER(window), GTK_WIDGET(view));

  // Show the window when Flutter renders.
  g_signal_connect_swapped(view, "first-frame", G_CALLBACK(first_frame_cb), self);
  gtk_widget_realize(GTK_WIDGET(view));

  fl_register_plugins(FL_PLUGIN_REGISTRY(view));

  g_autoptr(FlStandardMethodCodec) codec = fl_standard_method_codec_new();
  self->channel = fl_method_channel_new(fl_engine_get_binary_messenger(fl_view_get_engine(view)),
                                        "org.oboro.Installer/window", FL_METHOD_CODEC(codec));
  fl_method_channel_set_method_call_handler(self->channel, method_call_cb, self, nullptr);

  gtk_widget_grab_focus(GTK_WIDGET(view));
}

// Implements GApplication::local_command_line.
static gboolean my_application_local_command_line(GApplication* application, gchar*** arguments,
                                                  int* exit_status) {
  MyApplication* self = MY_APPLICATION(application);
  // Strip out the first argument as it is the binary name.
  self->dart_entrypoint_arguments = g_strdupv(*arguments + 1);

  g_autoptr(GError) error = nullptr;
  if (!g_application_register(application, nullptr, &error)) {
    g_warning("Failed to register: %s", error->message);
    *exit_status = 1;
    return TRUE;
  }

  g_application_activate(application);
  *exit_status = 0;

  return TRUE;
}

// Implements GApplication::startup.
static void my_application_startup(GApplication* application) {
  G_APPLICATION_CLASS(my_application_parent_class)->startup(application);
  static const int kSignals[] = {SIGTERM, SIGHUP, SIGINT};
  for (int signum : kSignals) {
    g_unix_signal_add(signum, terminate_cb, GINT_TO_POINTER(signum));
  }
}

// Implements GApplication::shutdown: the window has closed.
static void my_application_shutdown(GApplication* application) {
  show_dock(MY_APPLICATION(application), TRUE);
  G_APPLICATION_CLASS(my_application_parent_class)->shutdown(application);
}

// Implements GObject::dispose.
static void my_application_dispose(GObject* object) {
  MyApplication* self = MY_APPLICATION(object);
  g_clear_pointer(&self->dart_entrypoint_arguments, g_strfreev);
  g_clear_object(&self->channel);
  G_OBJECT_CLASS(my_application_parent_class)->dispose(object);
}

static void my_application_class_init(MyApplicationClass* klass) {
  G_APPLICATION_CLASS(klass)->activate = my_application_activate;
  G_APPLICATION_CLASS(klass)->local_command_line = my_application_local_command_line;
  G_APPLICATION_CLASS(klass)->startup = my_application_startup;
  G_APPLICATION_CLASS(klass)->shutdown = my_application_shutdown;
  G_OBJECT_CLASS(klass)->dispose = my_application_dispose;
}

static void my_application_init(MyApplication* self) {}

MyApplication* my_application_new() {
  // The program name is the application ID, so that the dock matches the
  // window to the installer's launcher (org.oboro.Installer.desktop).
  g_set_prgname(APPLICATION_ID);

  // One installer at a time: a second start reaches the first one, which
  // raises its window (activate above).
  return MY_APPLICATION(g_object_new(my_application_get_type(), "application-id", APPLICATION_ID, "flags",
                                     G_APPLICATION_DEFAULT_FLAGS, nullptr));
}
