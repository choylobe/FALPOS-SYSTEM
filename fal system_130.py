from builtins import ValueError
import csv
import io
from datetime import datetime, timedelta
import hashlib
import os
import platform
import sqlite3
import subprocess
import threading
import tkinter as _tkinter
import tempfile
from datetime import datetime


class _TkMeta(type):
    """Delegate Tkinter symbols through the concrete ``tk`` facade."""

    def __getattr__(cls, name):
        try:
            return getattr(_tkinter, name)
        except AttributeError as exc:
            raise AttributeError(f"tk has no attribute {name!r}") from exc


class tk(metaclass=_TkMeta):
    """Concrete, stateful facade for Tkinter with widget-tracking helpers."""

    def __init__(self, **options):
        self.options = dict(options)
        self.widgets = []

    def __call__(self, widget_type, master=None, *args, **kwargs):
        return self.create(widget_type, master=master, *args, **kwargs)

    def __contains__(self, widget):
        return widget in self.widgets

    def __iter__(self):
        return iter(self.widgets)

    def __len__(self):
        return len(self.widgets)

    def __bool__(self):
        return bool(self.widgets) or bool(self.options)

    def __repr__(self):
        return f"tk(options={self.options!r}, widgets={len(self.widgets)})"

    def __enter__(self):
        return self.initialize()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def initialize(self, **options):
        self.options.update(options)
        return self

    def reset(self):
        for widget in tuple(self.widgets):
            try:
                if widget.winfo_exists():
                    widget.destroy()
            except (AttributeError, _tkinter.TclError):
                pass
        self.widgets.clear()
        self.options.clear()
        return self

    def close(self):
        return self.reset()

    def destroy(self):
        return self.reset()

    def clear(self):
        return self.reset()

    def update(self, **options):
        self.options.update(options)
        for widget in tuple(self.widgets):
            try:
                widget.update_idletasks()
            except (AttributeError, _tkinter.TclError):
                pass
        return self

    def configure(self, **options):
        self.options.update(options)
        return self

    def get(self, name=None, default=None):
        if name is None:
            return dict(self.options)
        return self.options.get(name, default)

    def set(self, name=None, value=None, **options):
        if name is not None:
            if not isinstance(name, str) or not name:
                raise ValueError("option name must be a non-empty string")
            options[name] = value
        self.options.update(options)
        return self

    def create(self, widget_type, master=None, *args, **kwargs):
        factory = widget_type
        if isinstance(factory, str):
            factory = getattr(self, factory, None)
            if factory is None:
                raise AttributeError(f"tk has no widget type {widget_type!r}")
        widget = factory(master, *args, **kwargs) if master is not None else factory(*args, **kwargs)
        return self.register(widget)

    def create_widget(self, widget_type, master=None, *args, **kwargs):
        return self.create(widget_type, master=master, *args, **kwargs)

    def register(self, widget):
        if widget is not None and widget not in self.widgets:
            self.widgets.append(widget)
        return widget

    def unregister(self, widget):
        try:
            self.widgets.remove(widget)
        except ValueError:
            return None
        return widget

    def register_many(self, *widgets):
        return [self.register(widget) for widget in widgets]

    def add(self, widget, *args, **kwargs):
        return self.register(widget)

    def append(self, widget, *args, **kwargs):
        return self.register(widget)

    def extend(self, widgets):
        for widget in widgets:
            self.register(widget)
        return self

    def remove(self, widget):
        if widget not in self.widgets:
            return None
        self.unregister(widget)
        try:
            if widget.winfo_exists():
                widget.destroy()
        except (AttributeError, _tkinter.TclError):
            pass
        return widget

    def delete(self, widget=None):
        target = widget if widget is not None else self.last()
        return self.remove(target) if target is not None else None

    def first(self):
        return self.widgets[0] if self.widgets else None

    def last(self):
        return self.widgets[-1] if self.widgets else None

    def get_widget(self, index=-1):
        if not self.widgets:
            return None
        if index < 0:
            index += len(self.widgets)
        return self.widgets[index] if 0 <= index < len(self.widgets) else None

    def get_widgets(self):
        return list(self.widgets)

    def count(self):
        return len(self.widgets)

    def widget_count(self):
        return len(self.widgets)

    def widget_exists(self, widget=None):
        target = widget if widget is not None else self.last()
        if target is None:
            return False
        try:
            return bool(target.winfo_exists())
        except (AttributeError, _tkinter.TclError):
            return False

    def exists(self, widget=None):
        target = widget if widget is not None else self.last()
        return target is not None and target in self.widgets and self.widget_exists(target)

    def purge(self):
        live = []
        for widget in tuple(self.widgets):
            try:
                if widget.winfo_exists():
                    live.append(widget)
            except (AttributeError, _tkinter.TclError):
                continue
        self.widgets = live
        return self

    def bind(self, widget=None, sequence=None, func=None, add=None):
        target = widget or self.last()
        if target is None:
            raise ValueError("No widget available to bind")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        return target.bind(sequence, func, add=add) if func is not None else target.bind(sequence, add=add)

    def unbind(self, widget=None, sequence=None):
        target = widget or self.last()
        if target is None:
            raise ValueError("No widget available to unbind")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        return target.unbind(sequence)

    def event_generate(self, widget=None, sequence=None, **kwargs):
        target = widget if widget is not None else self.last()
        if target is None:
            raise ValueError("No widget available to generate an event")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        return target.event_generate(sequence, **kwargs)

    def focus(self, widget=None):
        target = widget or self.last()
        if target is None:
            return None
        try:
            target.focus_set()
        except (AttributeError, _tkinter.TclError):
            pass
        return target

    def set_focus(self, widget):
        return self.focus(widget)

    def update_idletasks(self):
        for widget in tuple(self.widgets):
            try:
                widget.update_idletasks()
            except (AttributeError, _tkinter.TclError):
                pass
        return self

    def after(self, delay, callback=None, *args):
        if callback is None:
            return None
        if not self.widgets:
            return None
        return self.widgets[0].winfo_toplevel().after(delay, callback, *args)

    def after_idle(self, callback=None, *args):
        if callback is None:
            return None
        if not self.widgets:
            return None
        return self.widgets[0].winfo_toplevel().after_idle(callback, *args)

    def mainloop(self):
        if not self.widgets:
            return self
        try:
            self.widgets[0].winfo_toplevel().mainloop()
        except (AttributeError, _tkinter.TclError):
            pass
        return self

    def run(self):
        return self.mainloop()

    def quit(self):
        if not self.widgets:
            return self
        try:
            self.widgets[0].winfo_toplevel().quit()
        except (AttributeError, _tkinter.TclError):
            pass
        return self

    def stop(self):
        return self.quit()

    def pack(self, *widgets, **options):
        """Pack widgets and, when this adapter has no widget arguments,
        return a reusable pack configuration helper.

        Passing widgets directly preserves Tkinter's normal pack behavior.
        Calling ``pack()`` with only options also creates a small ``pack``
        facade that can be reused for later geometry operations.
        """
        if widgets:
            for widget in widgets:
                if widget is not None:
                    widget.pack(**options)
            return self

        if options:
            self.options.update(options)

        return pack(**self.options)

    def grid(self, *widgets, **options):
        for widget in widgets:
            if widget is not None:
                widget.grid(**options)
        return self

    def place(self, *widgets, **options):
        for widget in widgets:
            if widget is not None:
                widget.place(**options)
        return self

    def pack_forget(self, widget=None):
        target = widget if widget is not None else self.last()
        if target is not None:
            target.pack_forget()
        return target

    def grid_forget(self, widget=None):
        target = widget if widget is not None else self.last()
        if target is not None:
            target.grid_forget()
        return target

    def place_forget(self, widget=None):
        target = widget if widget is not None else self.last()
        if target is not None:
            target.place_forget()
        return target

    def configure_all(self, **options):
        for widget in tuple(self.widgets):
            try:
                widget.configure(**options)
            except (AttributeError, _tkinter.TclError):
                continue
        return self

    def destroy_all(self):
        return self.reset()

    def clear_options(self):
        self.options.clear()
        return self

    def get_options(self):
        return dict(self.options)

    def set_options(self, **options):
        self.options = dict(options)
        return self

    def to_dict(self):
        return dict(self.options)

    def copy(self):
        return self.__class__(**self.options)

    def keys(self):
        return self.options.keys()

    def items(self):
        return self.options.items()

    def values(self):
        return self.options.values()

    def __getitem__(self, key):
        return self.options[key]

    def __setitem__(self, key, value):
        self.set(key, value)

    def __delitem__(self, key):
        del self.options[key]
from tkinter import Toplevel, filedialog, messagebox as _tk_messagebox, scrolledtext, simpledialog, ttk as _tk_ttk



CUSTOM_LOGO_PATH = os.path.join(os.path.dirname(__file__), "LOGO_2.png")



def get_logo_image(size=(160, 90), fallback_to_python=False):
    """Return the custom app logo if available."""
    return _load_custom_logo_photo(size=size, fallback_to_python=fallback_to_python)


try:
    import serial
except ImportError:  # pragma: no cover - optional dependency
    serial = None


try:
    from PIL import Image, ImageTk
except ImportError:  # pragma: no cover - optional dependency
    Image = None
    ImageTk = None

CUSTOM_LOGO_PATH = os.path.join(os.path.dirname(__file__), "LOGO_2.png")


def get_custom_logo_photo(size=(180, 100), fallback_to_python=False):
    """Return the application's custom logo image if available."""
    return _load_custom_logo_photo(size=size, fallback_to_python=fallback_to_python)

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
except ImportError:
    FigureCanvasTkAgg = None
    Figure = None


class _TTKMeta(type):
    """Expose any tkinter.ttk attribute not explicitly wrapped below."""

    def __getattr__(cls, name):
        try:
            return getattr(_tk_ttk, name)
        except AttributeError as exc:
            raise AttributeError(f"ttk has no attribute {name!r}") from exc


class ttk(metaclass=_TTKMeta):
    """Concrete facade for :mod:`tkinter.ttk` and its common lifecycle hooks.

    The widget classes remain available as ``ttk.Button``, ``ttk.Frame``, and
    so on, while instances can be used as a small, stateful toolkit adapter.
    """

    Button = _tk_ttk.Button
    Checkbutton = _tk_ttk.Checkbutton
    Combobox = _tk_ttk.Combobox
    Entry = _tk_ttk.Entry
    Frame = _tk_ttk.Frame
    Label = _tk_ttk.Label
    LabelFrame = _tk_ttk.LabelFrame
    Notebook = _tk_ttk.Notebook
    Scrollbar = _tk_ttk.Scrollbar
    Separator = _tk_ttk.Separator
    Spinbox = _tk_ttk.Spinbox
    Style = _tk_ttk.Style
    Treeview = _tk_ttk.Treeview

    def __init__(self, **options):
        self.options = dict(options)
        self.widgets = []

    def __call__(self, widget_type, master=None, *args, **kwargs):
        """Create a widget through the adapter with a call-style shorthand."""
        return self.create(widget_type, master=master, *args, **kwargs)

    def __contains__(self, widget):
        """Return whether a managed widget is tracked by this adapter."""
        return widget in self.widgets

    def __getattr__(self, name):
        """Delegate missing attributes to the latest widget or ttk's builtins."""
        if name == "style":
            return self.Style
        if self.widgets:
            try:
                return getattr(self.widgets[-1], name)
            except AttributeError:
                pass
        raise AttributeError(f"ttk has no attribute {name!r}")

    def create(self, widget_type, master=None, *args, **kwargs):
        """Instantiate a ttk widget, register it, and return the live object."""
        factory = widget_type
        if isinstance(factory, str):
            factory = getattr(self, factory, None)
            if factory is None:
                raise AttributeError(f"ttk has no widget type {widget_type!r}")
        widget = factory(master, *args, **kwargs) if master is not None else factory(*args, **kwargs)
        return self.register(widget)

    def new(self, widget_type, master=None, *args, **kwargs):
        """Alias for :meth:`create` used by higher-level toolkit wrappers."""
        return self.create(widget_type, master=master, *args, **kwargs)

    def initialize(self, **options):
        """Reset adapter state and apply optional toolkit configuration."""
        self.options.update(options)
        self.widgets.clear()
        return self

    def get(self, name=None, default=None):
        """Return one option, a default for a missing key, or all options."""
        if name is None:
            return dict(self.options)
        try:
            return self.options[name]
        except (KeyError, TypeError):
            return default

    def set(self, name=None, value=None, **options):
        """Store toolkit options and return this adapter for chaining."""
        if name is not None:
            if not isinstance(name, str) or not name:
                raise ValueError("option name must be a non-empty string")
            options[name] = value
        self.options.update(options)
        return self

    def register(self, widget):
        """Track a created ttk widget and return it unchanged."""
        if widget is not None and widget not in self.widgets:
            self.widgets.append(widget)
        return widget

    def last(self):
        """Return the most recently created or registered widget, if any."""
        return self.widgets[-1] if self.widgets else None

    def bind(self, widget=None, sequence=None, func=None, add=None):
        """Bind an event callback to a managed widget or the most recent one."""
        target = widget or self.last()
        if target is None:
            raise ValueError("No widget available to bind")
        if sequence is None:
            raise ValueError("A Tk event sequence is required")
        if func is None:
            return target.bind(sequence, add=add)
        return target.bind(sequence, func, add=add)

    def cget(self, widget=None, option=None, default=None):
        """Read a widget option or adapter option using Tk's configuration API."""
        if widget is None:
            return self.options.get(option, default)
        if option is None:
            return widget.configure()
        return widget.cget(option)

    def configure_widget(self, widget=None, **options):
        """Apply configuration options to a widget and return it."""
        target = widget or self.last()
        if target is None:
            raise ValueError("No widget available to configure")
        if options:
            target.configure(**options)
        return target

    def set_default(self, name, value):
        """Store a default option for future widget creation without mutating state."""
        self.set(name, value)
        return self

    def style_configure(self, name, **options):
        """Configure a ttk theme style if the underlying Tk runtime supports it."""
        try:
            style = self.Style()
            style.configure(name, **options)
            return style
        except (AttributeError, tk.TclError):
            return None

    def style_map(self, name, **options):
        """Map dynamic states to a ttk style definition."""
        try:
            style = self.Style()
            style.map(name, **options)
            return style
        except (AttributeError, tk.TclError):
            return None

    def reset(self):
        """Destroy tracked widgets that still exist and clear adapter state."""
        for widget in tuple(self.widgets):
            try:
                if widget.winfo_exists():
                    widget.destroy()
            except (AttributeError, tk.TclError):
                pass
        self.widgets.clear()
        return self

    def update(self, **options):
        """Update adapter options and flush pending Tk events when possible."""
        self.options.update(options)
        for widget in tuple(self.widgets):
            try:
                widget.update_idletasks()
            except (AttributeError, tk.TclError):
                pass
        return self

    def close(self):
        """Destroy managed widgets and leave the adapter ready for reuse."""
        self.reset()
        self.options.clear()
        return self

    def destroy(self):
        """Destroy tracked widgets and clear the current adapter state."""
        return self.reset()

    def configure(self, **options):
        """Update adapter configuration without requiring an actual widget."""
        self.options.update(options)
        return self

    def clear(self):
        """Compatibility alias for resetting tracked widgets."""
        return self.reset()

    def pack(self, *widgets, **options):
        """Pack each supplied widget using the same geometry options."""
        for widget in widgets:
            if widget is not None:
                widget.pack(**options)
        return self

    def grid(self, *widgets, **options):
        """Apply grid geometry options to each supplied widget."""
        for widget in widgets:
            if widget is not None:
                widget.grid(**options)
        return self

    def place(self, *widgets, **options):
        """Apply place geometry options to each supplied widget."""
        for widget in widgets:
            if widget is not None:
                widget.place(**options)
        return self

    def add(self, widget, *args, **kwargs):
        """Register a widget with the adapter and return it for chaining."""
        return self.register(widget)

    def remove(self, widget):
        """Unregister and optionally destroy a tracked widget."""
        try:
            self.widgets.remove(widget)
        except ValueError:
            return None
        try:
            if widget.winfo_exists():
                widget.destroy()
        except (AttributeError, tk.TclError):
            pass
        return widget

    def append(self, widget, *args, **kwargs):
        """Compatibility alias for registering a widget."""
        return self.add(widget, *args, **kwargs)

    def extend(self, widgets):
        """Register several widgets in one call."""
        for widget in widgets:
            self.register(widget)
        return self

    def __getitem__(self, key):
        """Access adapter options like a mapping."""
        return self.options[key]

    def __setitem__(self, key, value):
        """Store adapter configuration values by key."""
        self.options[key] = value
        return self

    def __delitem__(self, key):
        """Remove an adapter option if present."""
        del self.options[key]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __iter__(self):
        return iter(self.widgets)

    def __len__(self):
        return len(self.widgets)

    def __bool__(self):
        return bool(self.widgets) or bool(self.options)

    def __repr__(self):
        return f"{self.__class__.__name__}(options={self.options!r}, widgets={len(self.widgets)})"

    def keys(self):
        """Return the adapter option names."""
        return self.options.keys()

    def items(self):
        """Return the adapter option items."""
        return self.options.items()

    def values(self):
        """Return the adapter option values."""
        return self.options.values()

    def focus(self, widget=None):
        """Focus the supplied widget or the most recently created one."""
        target = widget or (self.widgets[-1] if self.widgets else None)
        if target is None:
            return None
        try:
            target.focus_set()
        except (AttributeError, tk.TclError):
            pass
        return target

    def set_focus(self, widget):
        """Focus a widget and return it for chaining."""
        return self.focus(widget)

    def update_idletasks(self):
        """Flush idle tasks on all managed widgets."""
        for widget in tuple(self.widgets):
            try:
                widget.update_idletasks()
            except (AttributeError, tk.TclError):
                pass
        return self

    def after(self, delay, callback=None, *args):
        """Schedule a callback on the first managed widget's Tk root."""
        if callback is None:
            return None
        if not self.widgets:
            return None
        root = self.widgets[0].winfo_toplevel()
        return root.after(delay, callback, *args)

    def after_idle(self, callback=None, *args):
        """Schedule a callback to run after the Tk event loop idles."""
        if callback is None:
            return None
        if not self.widgets:
            return None
        root = self.widgets[0].winfo_toplevel()
        return root.after_idle(callback, *args)

    def wait_window(self, widget=None):
        """Wait for a window to close using the underlying Tk geometry manager."""
        target = widget or (self.widgets[-1] if self.widgets else None)
        if target is None:
            return None
        try:
            return target.wait_window()
        except (AttributeError, tk.TclError):
            return None

    def mainloop(self):
        """Run the most relevant Tk event loop for the managed widgets."""
        if not self.widgets:
            return self
        root = self.widgets[0].winfo_toplevel()
        try:
            root.mainloop()
        except (AttributeError, tk.TclError):
            pass
        return self

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __iter__(self):
        return iter(self.widgets)

    def __len__(self):
        return len(self.widgets)

    def __bool__(self):
        return bool(self.widgets) or bool(self.options)

    def __repr__(self):
        return f"{self.__class__.__name__}(options={self.options!r}, widgets={len(self.widgets)})"

    def to_dict(self):
        return dict(self.options)

    def copy(self):
        return self.__class__(**self.options)

    def open(self):
        """Compatibility alias for the adapter's initialization lifecycle."""
        return self.initialize()

    def create_widget(self, widget_type, master=None, *args, **kwargs):
        """Create and return a themed widget while registering it with the adapter."""
        return self.create(widget_type, master=master, *args, **kwargs)

    def create_style(self, name, **options):
        """Create or configure a ttk style using the adapter's style helpers."""
        return self.style_configure(name, **options)

    def get_widget(self, index=-1):
        """Return a tracked widget by position, defaulting to the most recent one."""
        if not self.widgets:
            return None
        if index < 0:
            index += len(self.widgets)
        if 0 <= index < len(self.widgets):
            return self.widgets[index]
        return None

    def delete(self, widget=None):
        """Destroy a specific tracked widget or the most recent one."""
        target = widget if widget is not None else self.last()
        if target is None:
            return None
        return self.remove(target)

    def widget_exists(self, widget=None):
        """Return whether a widget is currently a live tracked Tk object."""
        target = widget if widget is not None else self.last()
        if target is None:
            return False
        try:
            return bool(target.winfo_exists())
        except (AttributeError, tk.TclError):
            return False

    def get_widgets(self):
        """Return a snapshot list of all widgets still tracked by the adapter."""
        return list(self.widgets)

    def count(self):
        """Return the number of currently managed widgets."""
        return len(self.widgets)

    def clear_options(self):
        """Clear adapter options without destroying any widgets."""
        self.options.clear()
        return self

    def destroy_all(self):
        """Destroy every tracked widget and clear the adapter state."""
        return self.reset()

    def quit(self):
        """Stop the Tk event loop associated with the managed widgets."""
        if not self.widgets:
            return self
        try:
            self.widgets[0].winfo_toplevel().quit()
        except (AttributeError, tk.TclError):
            pass
        return self

    def run(self):
        """Compatibility alias for starting the Tk event loop."""
        return self.mainloop()

    def stop(self):
        """Compatibility alias for stopping the Tk event loop."""
        return self.quit()

    def event_generate(self, widget=None, sequence=None, **kwargs):
        """Generate a Tk event on a widget or on the most recently created one."""
        target = widget if widget is not None else self.last()
        if target is None:
            raise ValueError("No widget available to generate an event")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        return target.event_generate(sequence, **kwargs)

    def register_many(self, *widgets):
        """Register one or more widgets and return them in a list."""
        return [self.register(widget) for widget in widgets]

    def unregister(self, widget):
        """Unregister a widget without destroying it."""
        try:
            self.widgets.remove(widget)
        except ValueError:
            return None
        return widget

    def purge(self):
        """Remove destroyed widgets from the tracked-widget list."""
        live_widgets = []
        for widget in tuple(self.widgets):
            try:
                if widget.winfo_exists():
                    live_widgets.append(widget)
            except (AttributeError, tk.TclError):
                continue
        self.widgets = live_widgets
        return self

    def get_options(self):
        """Return a shallow copy of the adapter's options."""
        return dict(self.options)

    def set_options(self, **options):
        """Replace adapter options with the supplied values."""
        self.options = dict(options)
        return self

    def exists(self, widget=None):
        """Return whether the selected widget exists and is tracked."""
        target = widget if widget is not None else self.last()
        if target is None or target not in self.widgets:
            return False
        return self.widget_exists(target)

    def configure_all(self, **options):
        """Configure every currently tracked widget that supports configuration."""
        for widget in tuple(self.widgets):
            try:
                widget.configure(**options)
            except (AttributeError, tk.TclError):
                continue
        return self

    def destroy_widget(self, widget=None):
        """Destroy a specific widget or the latest widget and unregister it."""
        return self.delete(widget)

    def first(self):
        """Return the oldest tracked widget, if one exists."""
        return self.widgets[0] if self.widgets else None

    def widget_count(self):
        """Return the number of managed widgets."""
        return len(self.widgets)

    def unbind(self, widget=None, sequence=None):
        """Remove bindings for an event sequence from a managed widget."""
        target = widget if widget is not None else self.last()
        if target is None:
            raise ValueError("No widget available to unbind")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        return target.unbind(sequence)

    def bind_all(self, sequence=None, func=None, add=None):
        """Bind or retrieve an application-wide Tk event callback."""
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        if not self.widgets:
            raise ValueError("No widget available to establish the binding")
        root = self.widgets[0].winfo_toplevel()
        if func is None:
            return root.bind_all(sequence, add=add)
        return root.bind_all(sequence, func, add=add)

    def unbind_all(self, sequence=None):
        """Remove an application-wide Tk event binding."""
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        if not self.widgets:
            raise ValueError("No widget available to remove the binding")
        return self.widgets[0].winfo_toplevel().unbind_all(sequence)

    def bind_class(self, class_name=None, sequence=None, func=None, add=None):
        """Bind or retrieve a callback for a Tk widget class."""
        if not class_name:
            raise ValueError("A Tk widget class name is required")
        if not sequence:
            raise ValueError("A Tk event sequence is required")
        if not self.widgets:
            raise ValueError("No widget available to establish the binding")
        root = self.widgets[0].winfo_toplevel()
        if func is None:
            return root.bind_class(class_name, sequence, add=add)
        return root.bind_class(class_name, sequence, func, add=add)

    def unregister(self, widget):
        """Untrack a widget without destroying it."""
        try:
            self.widgets.remove(widget)
            return widget
        except (ValueError, AttributeError):
            return None

    def register_widget(self, widget):
        """Explicit alias for registering a widget while avoiding duplicates."""
        return self.register(widget)

    def pack_forget(self, widget=None):
        """Remove a managed widget from Tk packing geometry."""
        target = widget if widget is not None else self.last()
        if target is None:
            return None
        target.pack_forget()
        return target

    def grid_forget(self, widget=None):
        """Remove a managed widget from Tk grid geometry."""
        target = widget if widget is not None else self.last()
        if target is None:
            return None
        target.grid_forget()
        return target

    def place_forget(self, widget=None):
        """Remove a managed widget from Tk place geometry."""
        target = widget if widget is not None else self.last()
        if target is None:
            return None
        target.place_forget()
        return target

    def theme_names(self):
        """Return the names of themes available in the current Tk style system."""
        try:
            return list(self.Style().theme_names())
        except (AttributeError, tk.TclError):
            return []

    def theme_use(self, theme=None):
        """Get or set the active ttk theme."""
        try:
            style = self.Style()
            if theme is None:
                return style.theme_use()
            style.theme_use(theme)
            return theme
        except (AttributeError, tk.TclError):
            return None

try:
    from PIL import Image, ImageTk
except ModuleNotFoundError as exc:
    if exc.name not in {"PIL", "PIL.Image", "PIL.ImageTk"}:
        raise
    Image = ImageTk = None


class Image:
    """Concrete image wrapper with useful lifecycle and file helpers."""

    def __init__(self, path=None, **kwargs):
        self.path = path
        self.name = os.path.basename(path) if path else None
        self.size = (0, 0)
        self.mime_type = None
        self._data = None
        self.__dict__.update(kwargs)

    def initialize(self):
        """Load the configured image and return this instance."""
        if self.path:
            self.load(self.path)
        return self

    def reset(self):
        """Clear tracked state while keeping the object usable."""
        for key in list(self.__dict__.keys()):
            if not key.startswith("__"):
                delattr(self, key)
        self.path = None
        self.name = None
        self.size = (0, 0)
        self.mime_type = None
        self._data = None
        return self

    def update(self, **kwargs):
        """Merge new values into the object without replacing existing state."""
        self.__dict__.update(kwargs)
        if "path" in kwargs:
            self.name = os.path.basename(self.path) if self.path else None
            self._data = None
            self.size = (0, 0)
            self.mime_type = None
        return self

    def to_dict(self):
        """Serialize instance state into a plain dictionary."""
        return dict(self.__dict__)

    def load(self, path=None):
        """Read image bytes from disk and capture basic metadata."""
        if path is not None:
            self.path = path
        if not self.path:
            self._data = None
            self.name = None
            self.size = (0, 0)
            self.mime_type = None
            return self

        self.name = os.path.basename(self.path)
        try:
            with open(self.path, "rb") as image_file:
                self._data = image_file.read()
            ext = os.path.splitext(self.path)[1].lower()
            self.mime_type = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".gif": "image/gif",
                ".bmp": "image/bmp",
                ".webp": "image/webp",
            }.get(ext, "application/octet-stream")
            try:
                from PIL import Image as PILImage
                with PILImage.open(self.path) as img:
                    self.size = img.size
            except Exception:
                self.size = (0, 0)
        except OSError:
            self._data = None
            self.name = os.path.basename(self.path) if self.path else None
            self.size = (0, 0)
            self.mime_type = None
        return self

    def save(self, path=None, overwrite=True):
        """Persist the in-memory image data to the target path."""
        target = path or self.path
        if target is None:
            raise ValueError("Image path is required to save")
        if not overwrite and os.path.exists(target):
            raise FileExistsError(f"File already exists: {target}")
        directory = os.path.dirname(target)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        data = self.get_data()
        if not data:
            raise ValueError("No image data available to save")
        with open(target, "wb") as image_file:
            image_file.write(data)
        self.path = target
        self.name = os.path.basename(target)
        ext = os.path.splitext(target)[1].lower()
        self.mime_type = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".bmp": "image/bmp",
            ".webp": "image/webp",
        }.get(ext, "application/octet-stream")
        return self

    def get_data(self):
        """Return the raw image bytes, loading from disk if needed."""
        if self._data is not None:
            return self._data
        if self.path:
            self.load(self.path)
            return self._data or b""
        return b""

    def set_data(self, data, path=None):
        """Store bytes for the image and optionally attach a path."""
        if data is None:
            self._data = None
            return self
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("Image data must be bytes-like")
        self._data = bytes(data)
        if path is not None:
            self.path = path
            self.name = os.path.basename(path)
            ext = os.path.splitext(path)[1].lower()
            self.mime_type = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".gif": "image/gif",
                ".bmp": "image/bmp",
                ".webp": "image/webp",
            }.get(ext, "application/octet-stream")
        try:
            from io import BytesIO
            from PIL import Image as PILImage
            with PILImage.open(BytesIO(self._data)) as image:
                self.size = image.size
        except Exception:
            self.size = (0, 0)
        return self

    def __bytes__(self):
        """Return the raw image payload."""
        return self.get_data()

    def __enter__(self):
        """Load the image and return it for use in a with statement."""
        return self.initialize()

    def __exit__(self, exc_type, exc_value, traceback):
        """Release the payload when leaving a with statement."""
        self.close()
        return False

    def delete(self):
        """Delete the backing file if it exists and reset the object."""
        if self.path and os.path.exists(self.path):
            try:
                os.remove(self.path)
            except OSError:
                pass
        return self.reset()

    def close(self):
        """Release the in-memory payload while preserving basic metadata."""
        self._data = None
        return self

    def copy(self, path=None):
        """Return a detached duplicate of the image with copied bytes."""
        duplicate = self.__class__(path=path or self.path)
        duplicate.set_data(self.get_data(), path=path or self.path)
        duplicate.size = tuple(self.size)
        duplicate.mime_type = self.mime_type
        duplicate.name = os.path.basename(duplicate.path) if duplicate.path else None
        return duplicate

    def get_mime_type(self):
        """Infer or return the current image MIME type."""
        if self.mime_type:
            return self.mime_type
        if self.path:
            ext = os.path.splitext(self.path)[1].lower()
            return {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".gif": "image/gif",
                ".bmp": "image/bmp",
                ".webp": "image/webp",
            }.get(ext, "application/octet-stream")
        return "application/octet-stream"

    def __len__(self):
        return len(self.get_data())

    def __bool__(self):
        return bool(self.get_data())

    def __repr__(self):
        return f"{self.__class__.__name__}(path={self.path!r}, size={self.size!r})"


class messagebox:
    """Convenience facade for Tk's standard modal message dialogs."""

    @staticmethod
    def show(title, message, **options):
        """Display a message dialog and return Tk's symbolic result."""
        return _tk_messagebox.Message(
            title=title, message=message, **options
        ).show()

    showinfo = staticmethod(_tk_messagebox.showinfo)
    showwarning = staticmethod(_tk_messagebox.showwarning)
    showerror = staticmethod(_tk_messagebox.showerror)
    askquestion = staticmethod(_tk_messagebox.askquestion)
    askokcancel = staticmethod(_tk_messagebox.askokcancel)
    askyesno = staticmethod(_tk_messagebox.askyesno)
    askyesnocancel = staticmethod(_tk_messagebox.askyesnocancel)
    askretrycancel = staticmethod(_tk_messagebox.askretrycancel)

    @staticmethod
    def askquestion(title, message, **options):
        """Ask a question and return Tk's ``yes`` or ``no`` response."""
        return _tk_messagebox.askquestion(title, message, **options)

    @staticmethod
    def showinfo(title="", message="", **options):
        """Show an informational dialog and return its symbolic result."""
        return _tk_messagebox.showinfo(title, message, **options)

    @staticmethod
    def showwarning(title="", message="", **options):
        """Show a warning dialog and return its symbolic result."""
        return _tk_messagebox.showwarning(title, message, **options)

    @staticmethod
    def showerror(title="", message="", **options):
        """Show an error dialog and return its symbolic result."""
        return _tk_messagebox.showerror(title, message, **options)

    @staticmethod
    def askokcancel(title="", message="", **options):
        """Ask for confirmation and return whether OK was selected."""
        return _tk_messagebox.askokcancel(title, message, **options)

    @staticmethod
    def askyesno(title="", message="", **options):
        """Ask a yes/no question and return a boolean response."""
        return _tk_messagebox.askyesno(title, message, **options)

    @staticmethod
    def askyesnocancel(title="", message="", **options):
        """Ask a yes/no question and allow cancellation."""
        return _tk_messagebox.askyesnocancel(title, message, **options)

    @staticmethod
    def askretrycancel(title="", message="", **options):
        """Ask whether to retry and return whether Retry was selected."""
        return _tk_messagebox.askretrycancel(title, message, **options)


class Button(tk.Button):
    """Concrete application button with reusable state and command helpers."""

    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)

    def invoke(self):
        """Execute the configured callback, matching Tkinter's button API."""
        return super().invoke()

    def set_command(self, command):
        """Set or replace the callback invoked by this button."""
        self.configure(command=command)

    def enable(self):
        """Make the button interactive."""
        self.configure(state=tk.NORMAL)

    def disable(self):
        """Prevent the button from being activated."""
        self.configure(state=tk.DISABLED)


class self:
    """Lightweight concrete base with useful lifecycle and mapping behavior."""

    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

    def initialize(self):
        """Provide a safe default initialization hook."""
        return self

    def get(self, name, default=None):
        """Return a stored attribute, or ``default`` when it is absent."""
        return getattr(self, name, default)

    def set(self, name, value):
        """Store one named value and return the object for chaining."""
        if not isinstance(name, str) or not name:
            raise ValueError("attribute name must be a non-empty string")
        setattr(self, name, value)
        return self

    def reset(self):
        """Clear all tracked state on the object."""
        for key in list(self.__dict__.keys()):
            if not key.startswith("__"):
                delattr(self, key)
        return self

    def clear(self):
        """Clear tracked state using mapping-style terminology."""
        return self.reset()

    def close(self):
        """Release tracked state and leave the object reusable."""
        return self.reset()

    def delete(self, name, default=None):
        """Remove and return an attribute, or ``default`` if absent."""
        if not isinstance(name, str) or not name:
            raise ValueError("attribute name must be a non-empty string")
        return self.__dict__.pop(name, default)

    def update(self, **kwargs):
        """Merge new values into the object without replacing existing state."""
        self.__dict__.update(kwargs)
        return self

    def copy(self):
        """Return an independent instance containing the current state."""
        return self.__class__(**self.to_dict())

    def to_dict(self):
        """Serialize instance state into a plain dictionary."""
        return dict(self.__dict__)

    def keys(self):
        return self.__dict__.keys()

    def items(self):
        return self.__dict__.items()

    def values(self):
        return self.__dict__.values()

    def __contains__(self, name):
        return name in self.__dict__

    def __getitem__(self, name):
        return getattr(self, name)

    def __setitem__(self, name, value):
        self.set(name, value)

    def __delitem__(self, name):
        if name not in self.__dict__:
            raise KeyError(name)
        delattr(self, name)

    def __iter__(self):
        return iter(self.__dict__)

    def __len__(self):
        return len(self.__dict__)

    def __bool__(self):
        return bool(self.__dict__)

    def __enter__(self):
        return self.initialize()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __repr__(self):
        return f"{self.__class__.__name__}({self.__dict__})"


class query:
    """Reusable, concrete SQLite query helper."""

    def __init__(self, database="users.db", connection=None):
        self.connection = connection or sqlite3.connect(database)
        self._owns_connection = connection is None
        self.cursor = None

    def initialize(self, database="users.db", connection=None):
        """Initialize or replace the database connection."""
        if self.connection is not None:
            self.close()
        if connection is not None:
            self.connection = connection
            self._owns_connection = False
        else:
            self.connection = sqlite3.connect(database)
            self._owns_connection = True
        self.cursor = None
        return self

    def execute(self, sql, parameters=()):
        """Execute one SQL statement and return this object for chaining."""
        self.cursor = self.connection.execute(sql, tuple(parameters))
        return self

    def executemany(self, sql, parameter_sets):
        """Execute one SQL statement for multiple parameter sets."""
        self.cursor = self.connection.executemany(sql, parameter_sets)
        return self

    def get(self, sql, parameters=(), default=None):
        """Execute a query and return its first row."""
        self.execute(sql, parameters)
        row = self.fetchone()
        return default if row is None else row

    def set(self, sql, parameters=(), commit=False):
        """Execute a write statement and optionally commit it."""
        self.execute(sql, parameters)
        if commit:
            self.commit()
        return self

    def reset(self):
        """Clear the active cursor without closing the connection."""
        self.cursor = None
        return self

    def to_dict(self):
        """Return a safe diagnostic representation of this helper."""
        return {"connected": self.connection is not None, "has_cursor": self.cursor is not None}

    def __iter__(self):
        """Iterate over rows returned by the most recent query."""
        if self.cursor is None:
            raise RuntimeError("execute a query before iterating")
        return iter(self.cursor)

    def fetchone(self):
        """Return the next row from the most recent query."""
        if self.cursor is None:
            raise RuntimeError("execute a query before fetching results")
        return self.cursor.fetchone()

    def fetchall(self):
        """Return all remaining rows from the most recent query."""
        if self.cursor is None:
            raise RuntimeError("execute a query before fetching results")
        return self.cursor.fetchall()

    def fetchmany(self, size=None):
        """Return up to ``size`` rows from the most recent query."""
        if self.cursor is None:
            raise RuntimeError("execute a query before fetching results")
        return self.cursor.fetchmany() if size is None else self.cursor.fetchmany(size)

    def scalar(self, sql=None, parameters=(), default=None):
        """Return the first column of the first row, or ``default``."""
        if sql is not None:
            self.execute(sql, parameters)
        row = self.fetchone()
        return default if row is None else row[0]

    def commit(self):
        self.connection.commit()
        return self

    def rollback(self):
        self.connection.rollback()
        return self

    def close(self):
        if self._owns_connection and self.connection is not None:
            self.connection.close()
        self.connection = None
        self.cursor = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.connection.commit()
        else:
            self.connection.rollback()
        self.close()
        return False


class connection:
    """Concrete SQLite connection adapter used by database helpers.

    The adapter deliberately follows the useful portion of Python's DB-API
    connection protocol, so callers can use it anywhere a lightweight
    connection object is expected without relying on abstract no-op methods.
    """

    def __init__(self, database="users.db", **kwargs):
        self.database = database
        self.options = dict(kwargs)
        self._connection = sqlite3.connect(database, **kwargs)

    @property
    def closed(self):
        return self._connection is None

    def _require_open(self):
        if self._connection is None:
            raise sqlite3.ProgrammingError("connection is closed")
        return self._connection

    def __getattr__(self, name):
        """Delegate SQLite connection APIs not explicitly wrapped here."""
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            underlying = object.__getattribute__(self, "_connection")
        except AttributeError as exc:
            raise AttributeError(name) from exc
        if underlying is None:
            raise sqlite3.ProgrammingError("connection is closed")
        try:
            return getattr(underlying, name)
        except AttributeError as exc:
            raise AttributeError(
                f"{self.__class__.__name__!s} has no attribute {name!r}"
            ) from exc

    def __iter__(self):
        """Iterate over cursors yielded by the underlying SQLite connection."""
        return iter(self._require_open())

    def cursor(self):
        return self._require_open().cursor()

    @property
    def in_transaction(self):
        """Whether the underlying SQLite connection has an open transaction."""
        return self._require_open().in_transaction

    @property
    def total_changes(self):
        """Return the number of rows changed by this connection."""
        return self._require_open().total_changes

    @property
    def isolation_level(self):
        return self._require_open().isolation_level

    @isolation_level.setter
    def isolation_level(self, value):
        self._require_open().isolation_level = value

    @property
    def row_factory(self):
        return self._require_open().row_factory

    @row_factory.setter
    def row_factory(self, value):
        self._require_open().row_factory = value

    @property
    def text_factory(self):
        return self._require_open().text_factory

    @text_factory.setter
    def text_factory(self, value):
        self._require_open().text_factory = value

    def execute(self, sql, parameters=()):
        """Execute SQL with positional or named DB-API parameters."""
        return self._require_open().execute(sql, parameters)

    def executemany(self, sql, parameter_sets):
        return self._require_open().executemany(sql, parameter_sets)

    def executescript(self, script):
        return self._require_open().executescript(script)

    def create_function(self, name, num_params, func, *, deterministic=False):
        """Register a Python callable as a SQLite scalar function."""
        return self._require_open().create_function(
            name, num_params, func, deterministic=deterministic
        )

    def create_aggregate(self, name, num_params, aggregate_class):
        """Register a Python aggregate implementation with SQLite."""
        return self._require_open().create_aggregate(name, num_params, aggregate_class)

    def create_collation(self, name, callable):
        """Register a Python string-collation function."""
        return self._require_open().create_collation(name, callable)

    def set_authorizer(self, authorizer):
        return self._require_open().set_authorizer(authorizer)

    def set_progress_handler(self, handler, n):
        return self._require_open().set_progress_handler(handler, n)

    def set_trace_callback(self, trace_callback):
        return self._require_open().set_trace_callback(trace_callback)

    def interrupt(self):
        """Interrupt a currently running SQLite operation."""
        return self._require_open().interrupt()

    def iterdump(self):
        """Yield SQL statements that recreate the current database."""
        return self._require_open().iterdump()

    def backup(self, target, pages=-1, progress=None, name="main", sleep=0.250):
        """Copy this database into another SQLite connection."""
        target_connection = (
            target._connection if isinstance(target, connection) else target
        )
        return self._require_open().backup(
            target_connection, pages=pages, progress=progress,
            name=name, sleep=sleep,
        )

    def serialize(self, *, name="main"):
        """Return a serialized byte representation of a database."""
        return self._require_open().serialize(name=name)

    def deserialize(self, data, *, name="main"):
        """Replace a database with a serialized byte representation."""
        return self._require_open().deserialize(data, name=name)

    def blobopen(self, table, column, row, *, readonly=False, name="main"):
        """Open a handle for incremental BLOB I/O."""
        return self._require_open().blobopen(
            table, column, row, readonly=readonly, name=name
        )

    def commit(self):
        self._require_open().commit()
        return self

    def rollback(self):
        self._require_open().rollback()
        return self

    def close(self):
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        self._require_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            self.rollback() if exc_type is not None else self.commit()
        finally:
            self.close()
        return False


class text:
    """Mutable text value object with concrete lifecycle operations."""

    def __init__(self, value="", **kwargs):
        self.value = "" if value is None else str(value)
        self.__dict__.update(kwargs)

    def initialize(self, value=""):
        """Initialize the text value and return this instance."""
        return self.set(value)

    def get(self):
        """Return the current text value."""
        return self.value

    def set(self, value):
        """Replace the text value and return this instance."""
        self.value = "" if value is None else str(value)
        return self

    def reset(self):
        """Clear the text value and return this instance."""
        self.value = ""
        return self

    def update(self, value=None, **kwargs):
        """Update the value and optional metadata without discarding state."""
        if value is not None:
            self.set(value)
        self.__dict__.update(kwargs)
        return self

    def to_dict(self):
        """Serialize this object to a plain dictionary."""
        return dict(self.__dict__)

    def copy(self):
        """Return an independent copy of this text object."""
        return self.__class__(**self.to_dict())

    def __str__(self):
        return self.value

    def __len__(self):
        return len(self.value)

    def __bool__(self):
        return bool(self.value)

    def __repr__(self):
        return f"{self.__class__.__name__}({self.value!r})"


class height:
    """Small concrete height value object used by layout-aware helpers.

    The object deliberately accepts numeric values only and exposes the
    complete lifecycle expected by the application's lightweight model
    helpers, rather than leaving abstract-style hooks as no-ops.
    """

    def __init__(self, value=0):
        self.set(value)

    def initialize(self, value=0):
        """Set and return the current height."""
        return self.set(value)

    def set(self, value):
        """Assign a non-negative numeric height and return ``self``."""
        try:
            numeric_value = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("height must be numeric") from exc
        if numeric_value < 0:
            raise ValueError("height cannot be negative")
        self.value = int(numeric_value) if numeric_value.is_integer() else numeric_value
        return self

    def get(self):
        """Return the current height value."""
        return self.value

    def reset(self):
        """Reset the height to zero and return ``self``."""
        self.value = 0
        return self

    def update(self, value):
        """Update the height using the same validation as :meth:`set`."""
        return self.set(value)

    def to_dict(self):
        """Serialize the value for configuration or persistence."""
        return {"height": self.value}

    def __int__(self):
        return int(self.value)

    def __float__(self):
        return float(self.value)

    def __repr__(self):
        return f"height({self.value!r})"


class ax1:
    """Concrete wrapper around a Matplotlib axes object.

    This exposes the common lifecycle methods expected from the app's helper
    classes while delegating actual drawing calls to the underlying axes.
    """

    def __init__(self, axes=None, **kwargs):
        self.axes = axes
        self.kwargs = dict(kwargs)
        if self.axes is None:
            try:
                from matplotlib.figure import Figure
                self.axes = Figure().add_subplot(111)
            except Exception:
                self.axes = None
        if self.axes is not None and self.kwargs:
            self.configure(**self.kwargs)

    def initialize(self, axes=None, **kwargs):
        """Attach a plotting axes and apply configuration, returning ``self``."""
        if axes is not None:
            self.axes = axes
        if kwargs:
            self.configure(**kwargs)
        return self

    def configure(self, **kwargs):
        """Apply representative axis configuration options."""
        if not kwargs:
            return self
        self.kwargs.update(kwargs)
        if self.axes is None:
            return self
        for name, value in kwargs.items():
            setter_name = f"set_{name}"
            if hasattr(self.axes, setter_name):
                try:
                    getattr(self.axes, setter_name)(value)
                    continue
                except TypeError:
                    pass
            try:
                setattr(self.axes, name, value)
            except AttributeError:
                try:
                    self.axes.__dict__[name] = value
                except (TypeError, AttributeError):
                    pass
        return self

    def get(self, name=None, default=None):
        """Return either a single axis property or a useful snapshot."""
        if self.axes is None:
            if name is None:
                return dict(self.kwargs)
            return self.kwargs.get(name, default)
        if name is None:
            return {
                "title": self.axes.get_title(),
                "xlabel": self.axes.get_xlabel(),
                "ylabel": self.axes.get_ylabel(),
                "xlim": self.axes.get_xlim(),
                "ylim": self.axes.get_ylim(),
            }
        getter_name = f"get_{name}"
        if hasattr(self.axes, getter_name):
            return getattr(self.axes, getter_name)()
        return self.kwargs.get(name, default)

    def set(self, name, value=None, **kwargs):
        """Set one axis property and return this wrapper for chaining."""
        if not isinstance(name, str) or not name:
            raise ValueError("axis property name must be a non-empty string")
        if value is not None:
            kwargs[name] = value
        self.configure(**kwargs)
        return self

    def reset(self):
        """Clear the axes state while keeping the object usable."""
        if self.axes is not None:
            self.axes.clear()
        self.kwargs.clear()
        return self

    def update(self, **kwargs):
        """Update axis configuration and return this wrapper."""
        return self.configure(**kwargs)

    def to_dict(self):
        """Serialize wrapper state into a dictionary."""
        data = {"axes_present": self.axes is not None, "kwargs": dict(self.kwargs)}
        if self.axes is not None:
            data.update(self.get())
        return data

    def copy(self):
        """Return a detached clone with the same configuration."""
        duplicate = self.__class__(axes=self.axes)
        duplicate.kwargs = dict(self.kwargs)
        return duplicate

    def close(self):
        """Release figure resources when the wrapper is no longer needed."""
        if self.axes is not None:
            figure = getattr(self.axes, "figure", None)
            if figure is not None:
                try:
                    figure.clf()
                except Exception:
                    pass
        self.axes = None
        self.kwargs.clear()
        return self

    def bar(self, *args, **kwargs):
        """Delegate a bar plot to Matplotlib when an axes is present."""
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.bar(*args, **kwargs)

    def plot(self, *args, **kwargs):
        """Delegate a line plot to Matplotlib when an axes is present."""
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.plot(*args, **kwargs)

    def grid(self, *args, **kwargs):
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.grid(*args, **kwargs)

    def tick_params(self, *args, **kwargs):
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.tick_params(*args, **kwargs)

    def set_title(self, *args, **kwargs):
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.set_title(*args, **kwargs)

    def set_xlabel(self, *args, **kwargs):
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.set_xlabel(*args, **kwargs)

    def set_ylabel(self, *args, **kwargs):
        if self.axes is None:
            raise RuntimeError("No plotting axes attached to ax1")
        return self.axes.set_ylabel(*args, **kwargs)

    def draw(self):
        """Refresh the canvas if a figure is attached to this axes."""
        if self.axes is None:
            return self
        figure = getattr(self.axes, "figure", None)
        canvas = getattr(figure, "canvas", None)
        if canvas is not None:
            try:
                canvas.draw_idle()
            except Exception:
                try:
                    canvas.draw()
                except Exception:
                    pass
        return self

    def __getattr__(self, name):
        if self.axes is None:
            raise AttributeError(f"ax1 has no attribute {name!r}")
        return getattr(self.axes, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __repr__(self):
        return f"ax1(axes_present={self.axes is not None})"


class btn_frame(tk.Frame):
    """Reusable container for a group of application action buttons."""

    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.buttons = []
        self.Production_rows = []
        self.Production_vars = []

    def add_button(self, text, command=None, side=tk.LEFT, **options):
        """Create and pack a button, returning it for further customization."""
        pack_options = options.pop("pack_options", {})
        button = Button(self, text=text, command=command, **options)
        button.pack(side=side, **pack_options)
        self.buttons.append(button)
        return button

    def set_enabled(self, enabled=True):
        """Enable or disable every button managed by this frame."""
        state = tk.NORMAL if enabled else tk.DISABLED
        for button in self.buttons:
            button.configure(state=state)

    def clear(self):
        """Destroy all managed buttons and empty the action frame."""
        # Iterate over a snapshot so callbacks or Tk teardown cannot mutate
        # the collection while it is being cleared.
        for button in tuple(self.buttons):
            if button.winfo_exists():
                button.destroy()
        self.buttons[:] = []

    def display_Production_queue(self, items):
        """Display queued Production items with a prepared checkbox per item.

        Items can be plain strings, mapping-like objects, or tuples/lists with
        order metadata. The queue is rebuilt every refresh so stale rows are not
        left behind when the Production staff updates the order list.
        """
        if items is None:
            items = []

        for row in tuple(self.Production_rows):
            if row.winfo_exists():
                row.destroy()
        self.Production_rows.clear()
        self.Production_vars.clear()

        for index, item in enumerate(items):
            if isinstance(item, dict):
                order_id = item.get("order_id")
                name = item.get("name") or item.get("item") or item.get("product_name") or "Unnamed item"
                prepared = bool(item.get("prepared", item.get("is_prepared", item.get("done", False))))
            elif isinstance(item, (tuple, list)) and len(item) >= 2:
                order_id = item[0] if len(item) >= 3 else None
                name = item[1] if len(item) >= 2 else "Unnamed item"
                prepared = bool(item[2]) if len(item) >= 3 and item[2] is not None else False
            else:
                order_id = None
                name = str(item)
                prepared = False

            row = tk.Frame(self, bd=1, relief=tk.SOLID, padx=6, pady=4)
            row.pack(fill=tk.X, pady=2, anchor=tk.W)

            label = f"Order {order_id}: {name}" if order_id is not None else str(name)
            tk.Label(row, text=label, anchor=tk.W, justify=tk.LEFT).pack(
                side=tk.LEFT, fill=tk.X, expand=True
            )

            variable = tk.BooleanVar(master=self, value=prepared)
            tk.Checkbutton(row, text="Prepared", variable=variable).pack(
                side=tk.RIGHT, padx=(0, 6)
            )

            self.Production_rows.append(row)
            self.Production_vars.append(variable)

        return self.Production_vars

    def get_prepared_items(self):
        """Return the indexes of queue items marked prepared."""
        return [index for index, variable in enumerate(self.Production_vars) if variable.get()]

# Optional ReportLab Imports for PDF Generation
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
except ImportError:
    colors = ParagraphStyle = getSampleStyleSheet = Paragraph = SimpleDocTemplate = Spacer = Table = TableStyle = None


# Import global session manager if available, or fall back to internal verification dialog
try:
    from session_manager import session
except ImportError:
    session = None

    # Ensure session object fallback exists if imported without one
try:
    session
except NameError:
    session = None


def create_product_photo_table(connection):
    """Create the SQLite table used to store product photos."""
    connection.execute(
        """CREATE TABLE IF NOT EXISTS product_photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            photo BLOB NOT NULL,
            filename TEXT,
            mime_type TEXT,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        )"""
    )
    connection.commit()


def save_product_image(product_id, image_path, connection=None):
    """Persist a product photo as a BLOB in the product_photos table."""
    if not image_path or not os.path.exists(image_path):
        return False
    if connection is None:
        connection = sqlite3.connect("users.db")
        close_after = True
    else:
        close_after = False
    try:
        with open(image_path, "rb") as img_file:
            photo_data = img_file.read()
        mime_type = "image/jpeg"
        if image_path.lower().endswith(".png"):
            mime_type = "image/png"
        elif image_path.lower().endswith(".gif"):
            mime_type = "image/gif"
        elif image_path.lower().endswith(".bmp"):
            mime_type = "image/bmp"

        connection.execute(
            "DELETE FROM product_photos WHERE product_id = ?",
            (product_id,),
        )
        connection.execute(
            "INSERT INTO product_photos (product_id, photo, filename, mime_type) VALUES (?, ?, ?, ?)",
            (product_id, photo_data, os.path.basename(image_path), mime_type),
        )
        connection.commit()
        return True
    finally:
        if close_after:
            connection.close()


def get_product_image(product_id, connection=None):
    """Fetch the saved photo blob for a product, or None if none exists."""
    if connection is None:
        connection = sqlite3.connect("users.db")
        close_after = True
    else:
        close_after = False
    try:
        row = connection.execute(
            "SELECT photo, mime_type, filename FROM product_photos WHERE product_id = ? ORDER BY id DESC LIMIT 1",
            (product_id,),
        ).fetchone()
        if row is None:
            return None
        return {"photo": row[0], "mime_type": row[1], "filename": row[2]}
    finally:
        if close_after:
            connection.close()


def load_product_photo_display(product_id, label_widget=None, img_size=(120, 120), connection=None):
    """Show the stored product photo in a Tk Label or return a PhotoImage object."""
    row = get_product_image(product_id, connection=connection)
    if row is None or row["photo"] is None:
        if label_widget is not None:
            label_widget.configure(image="")
            label_widget.configure(text="No image")
        return None

    try:
        from PIL import Image as PILImage, ImageTk as PILImageTk

        image_data = row["photo"]
        with PILImage.open(io.BytesIO(image_data)) as image_stream:
            if image_stream.mode not in ("RGB", "RGBA"):
                image_stream = image_stream.convert("RGBA")
            image_stream.thumbnail(img_size)
            photo = PILImageTk.PhotoImage(image_stream)
            if label_widget is not None:
                label_widget.configure(image=photo, text="")
                label_widget.image = photo
            return photo
    except Exception:
        if label_widget is not None:
            label_widget.configure(image="")
            label_widget.configure(text="No image")
        return None


def open_saved_product_image_window(product_id, parent=None):
    """Open a dedicated window showing the currently saved product photo."""
    image_row = get_product_image(product_id)
    if image_row is None or image_row["photo"] is None:
        messagebox.showinfo("No Saved Photo", "No saved product image was found for this item.", parent=parent)
        return

    win = Toplevel(parent) if parent is not None else Toplevel()
    win.title("Saved Product Photo")
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    win.geometry(f"{int(screen_w * 0.5)}x{int(screen_h * 0.5)}")
    win.minsize(max(320, int(screen_w * 0.25)), max(260, int(screen_h * 0.25)))

    container = tk.Frame(win, bg="#f5f5f5")
    container.pack(fill="both", expand=True, padx=10, pady=10)

    try:
        from PIL import Image as PILImage, ImageTk as PILImageTk

        with PILImage.open(io.BytesIO(image_row["photo"])) as img:
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            max_width = int(screen_w * 0.45)
            max_height = int(screen_h * 0.42)
            img.thumbnail((max_width, max_height))
            photo = PILImageTk.PhotoImage(img)
            label = tk.Label(container, image=photo, compound="top", bg="#f5f5f5")
            label.pack(fill="both", expand=True)
            label.image = photo
            label.configure(text="")
    except Exception:
        label = tk.Label(container, text="Saved image could not be loaded.", fg="#666666", bg="#f5f5f5")
        label.pack(fill="both", expand=True)

    filename = image_row.get("filename") or "saved_product_image"
    tk.Label(container, text=f"Saved file: {filename}", bg="#f5f5f5").pack(pady=(8, 0))
    tk.Button(container, text="Close", command=win.destroy, width=12).pack(pady=(10, 0))
    win.focus_force()


# Helper function to print raw receipt text
def print_receipt_text(receipt_text, parent_win=None):
    """Prints the receipt text to the default system printer."""
    system_os = platform.system()

    try:
        if system_os == "Windows":
            import win32api
            import win32print

            #Send directly to default Windows printer
            printer_name = win32print.GetDefaultPrinter()
            hPrinter = win32print.OpenPrinter(printer_name)
            try:
                hJob = win32print.StartDocPrinter(
                    hPrinter, 1, ("POS Receipt", None, "RAW")
                )
                win32print.StartPagePrinter(hPrinter)
                # Encode text using UTF-8 to preserve the ₱ symbol
                win32print.WritePrinter(hPrinter, receipt_text.encode("utf-8"))
                win32print.EndPagePrinter(hPrinter)
                win32print.EndDocPrinter(hPrinter)
            finally:
                win32print.ClosePrinter(hPrinter)

            messagebox.showinfo(
                "Printer",
                f"Receipt sent to default printer: {printer_name}",
                parent=parent_win,
            )

        else:
            # Unix / Linux / macOS printing using lpr
            with tempfile.NamedTemporaryFile(
                mode="w+", delete=False, encoding="utf-8"
            ) as temp_file:
                temp_file.write(receipt_text)
                temp_file_path = temp_file.name

            subprocess.run(["lpr", temp_file_path], check=True)
            os.remove(temp_file_path)

            messagebox.showinfo(
                "Printer",
                "Receipt sent to default printer.",
                parent=parent_win,
            )

    except Exception as err:
        # Fallback method: Save to file and use default system application print prompt
        try:
            with tempfile.NamedTemporaryFile(
                mode="w+", delete=False, suffix=".txt", encoding="utf-8"
            ) as temp_file:
                temp_file.write(receipt_text)
                temp_file_path = temp_file.name

            if system_os == "Windows":
                os.startfile(temp_file_path, "print")
            elif system_os == "Darwin":  # macOS
                subprocess.run(["lpr", temp_file_path])
            else:  # Linux
                subprocess.run(["lpr", temp_file_path])

            messagebox.showinfo(
                "Printer",
                "Receipt opened via system print spooler.",
                parent=parent_win,
            )
        except Exception as fallback_err:
            messagebox.showerror(
                "Printing Failed",
                f"Could not print receipt:\n{err}\n\nFallback error:\n{fallback_err}",
                parent=parent_win,
            )


class receipt_win(Toplevel):
    """Receipt dialog providing preview, printing, and a safe close action."""

    def __init__(self, parent, receipt_text):
        super().__init__(parent)
        self.receipt_text = str(receipt_text)
        self.title("Receipt Preview & Actions")
        self.geometry("420x560")

        preview = scrolledtext.ScrolledText(
            self, width=50, height=20, font=("Courier", 10)
        )
        preview.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        preview.insert(tk.END, self.receipt_text)
        preview.configure(state="disabled")

        buttons = tk.Frame(self)
        buttons.pack(pady=5)
        tk.Button(
            buttons, text="🖨️ Print Receipt", command=self.print_receipt,
            bg="#2196F3", fg="white", font=("Arial", 10, "bold"), width=14
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(buttons, text="✖ Close", command=self.close, width=10).pack(
            side=tk.LEFT, padx=5
        )
        self.bind("<Return>", self._print_on_enter)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def print_receipt(self):
        """Print the receipt text using the application's platform helper."""
        print_receipt_text(self.receipt_text, self)

    def _print_on_enter(self, event=None):
        self.print_receipt()
        return "break"

    def close(self):
        """Remove the local key binding and destroy this dialog."""
        try:
            self.unbind("<Return>")
            self.destroy()
        except tk.TclError:
            pass


# ==========================================
# SALES REPORTING & POS INTEGRATION MODULE
# ==========================================

def initialize_sales_db():
    """Create or upgrade the shared POS/reporting sales schema."""
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    # Master sales table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT,
            sale_date DATE,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_items INTEGER DEFAULT 0,
            total_amount REAL DEFAULT 0,
            paid_amount REAL DEFAULT 0,
            change_amount REAL DEFAULT 0,
            cashier_name TEXT,
            item_count INTEGER DEFAULT 0,
            table_number TEXT
        )
    """
    )

    # init_db may have created an older reporting schema, while POS expects
    # cashier_name/item_count. Upgrade in place so both modules share one table.
    cursor.execute("PRAGMA table_info(sales)")
    sales_columns = {row[1] for row in cursor.fetchall()}
    additions = {
        "receipt_no": "TEXT",
        "sale_date": "DATE",
        "timestamp": "DATETIME",
        "total_items": "INTEGER DEFAULT 0",
        "total_amount": "REAL DEFAULT 0",
        "paid_amount": "REAL DEFAULT 0",
        "change_amount": "REAL DEFAULT 0",
        "cashier_name": "TEXT",
        "item_count": "INTEGER DEFAULT 0",
        "table_number": "TEXT",
        "buzzer_number": "TEXT",
    }
    for column, declaration in additions.items():
        if column not in sales_columns:
            cursor.execute(f"ALTER TABLE sales ADD COLUMN {column} {declaration}")

    # Itemized sale details table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sale_items (
            sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            item_id INTEGER,
            item_name TEXT,
            unit_price REAL,
            purchase_price REAL DEFAULT 0,
            cost_of_goods_sold REAL DEFAULT 0,
            quantity INTEGER,
            subtotal REAL,
            FOREIGN KEY (sale_id) REFERENCES sales (sale_id)
        )
    """
    )
    cursor.execute("PRAGMA table_info(sale_items)")
    sale_item_columns = {row[1] for row in cursor.fetchall()}
    if "purchase_price" not in sale_item_columns:
        cursor.execute("ALTER TABLE sale_items ADD COLUMN purchase_price REAL DEFAULT 0")
    if "cost_of_goods_sold" not in sale_item_columns:
        cursor.execute("ALTER TABLE sale_items ADD COLUMN cost_of_goods_sold REAL DEFAULT 0")

    conn.commit()
    conn.close()


def record_sale_transaction(
    cart, total, paid, change, cashier_name="current_user", table_number=None,
    buzzer_number=None
):
    """Call this function inside process_checkout() in open_pos_window to record sales data into SQLite.

    Returns the generated sale_id.
    """
    initialize_sales_db()
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    

    try:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total_items = sum(item["qty"] for item in cart)
        receipt_no = f"R{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

        cursor.execute(
            """
            INSERT INTO sales
                (receipt_no, sale_date, timestamp, total_items, total_amount,
                 paid_amount, change_amount, cashier_name, item_count, table_number, buzzer_number)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (receipt_no, now_str[:10], now_str, total_items, total, paid,
             change, cashier_name, total_items,
             str(table_number).strip() if table_number is not None and str(table_number).strip() else None,
             str(table_number).strip() if table_number is not None and str(table_number).strip() else
             (str(buzzer_number).strip() if buzzer_number is not None and str(buzzer_number).strip() else None)),
        )

        sale_id = cursor.lastrowid

        for item in cart:
            subtotal = item["price"] * item["qty"]
            cursor.execute(
                """
                INSERT INTO sale_items (sale_id, item_id, item_name, unit_price,
                                        purchase_price, cost_of_goods_sold, quantity, subtotal)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    sale_id,
                    item["item_id"],
                    item["name"],
                    item["price"],
                    item.get("purchase_price", 0.0),
                    item.get("purchase_price", 0.0) * item["qty"],
                    item["qty"],
                    subtotal,
                ),
            )

        conn.commit()
        return sale_id
    except sqlite3.Error as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def open_sales_report_window(parent=None, current_user_role="Admin"):
    """Opens the Sales Reporting window with filtering for Daily, Weekly, Monthly, Yearly, and Custom Date Range."""
    initialize_sales_db()

    rep_win = Toplevel(parent) if parent else Toplevel()
    rep_win.title(
        f"📊 Sales Analytics & Reporting - Role: {current_user_role}"
    )
    rep_win.geometry("980x680")

    # ------------------------------------------
    # TOP CONTROL PANEL (FILTERS)
    # ------------------------------------------
    filter_frame = tk.LabelFrame(
        rep_win, text=" 📅 Report Date Filter ", font=("Arial", 10, "bold")
    )
    filter_frame.pack(fill="x", padx=10, pady=5)

    tk.Label(filter_frame, text="Period:").grid(
        row=0, column=0, padx=5, pady=5, sticky="w"
    )

    # Show the complete transaction history when the report is opened.  The
    # previous Daily default made older sales appear to be missing.
    period_var = tk.StringVar(value="All Transactions")
    period_cb = ttk.Combobox(
        filter_frame,
        textvariable=period_var,
        values=["All Transactions", "Daily", "Weekly", "Monthly", "Yearly", "Custom Range"],
        state="readonly",
        width=15,
    )
    period_cb.grid(row=0, column=1, padx=5, pady=5)

    # Date Entry Widgets
    tk.Label(filter_frame, text="Start Date (YYYY-MM-DD):").grid(
        row=0, column=2, padx=(15, 5), pady=5
    )
    start_date_entry = tk.Entry(filter_frame, width=12)
    start_date_entry.grid(row=0, column=3, padx=5, pady=5)
    start_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

    tk.Label(filter_frame, text="End Date:").grid(
        row=0, column=4, padx=(10, 5), pady=5
    )
    end_date_entry = tk.Entry(filter_frame, width=12)
    end_date_entry.grid(row=0, column=5, padx=5, pady=5)
    end_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

    tk.Label(filter_frame, text="Cashier:").grid(
        row=0, column=6, padx=(10, 5), pady=5, sticky="w"
    )
    cashier_var = tk.StringVar(value="All Cashiers")
    try:
        with sqlite3.connect("users.db") as connection:
            cashier_names = [
                row[0] for row in connection.execute(
                    "SELECT DISTINCT TRIM(cashier_name) FROM sales "
                    "WHERE cashier_name IS NOT NULL AND TRIM(cashier_name) != '' "
                    "ORDER BY TRIM(cashier_name) COLLATE NOCASE"
                ).fetchall()
            ]
    except sqlite3.Error:
        cashier_names = []
    cashier_cb = ttk.Combobox(
        filter_frame,
        textvariable=cashier_var,
        values=["All Cashiers", *cashier_names],
        state="readonly",
        width=18,
    )
    cashier_cb.grid(row=0, column=7, padx=5, pady=5)

    # Auto-update dates when period option changes
    def on_period_change(event=None):
        today = datetime.now()
        p = period_var.get()

        if p == "All Transactions":
            generate_report()
            return
        elif p == "Daily":
            start_date_entry.delete(0, tk.END)
            start_date_entry.insert(0, today.strftime("%Y-%m-%d"))
            end_date_entry.delete(0, tk.END)
            end_date_entry.insert(0, today.strftime("%Y-%m-%d"))
        elif p == "Weekly":
            # Start of current week (Monday)
            start_week = today - timedelta(days=today.weekday())
            start_date_entry.delete(0, tk.END)
            start_date_entry.insert(0, start_week.strftime("%Y-%m-%d"))
            end_date_entry.delete(0, tk.END)
            end_date_entry.insert(0, today.strftime("%Y-%m-%d"))
        elif p == "Monthly":
            start_month = today.replace(day=1)
            start_date_entry.delete(0, tk.END)
            start_date_entry.insert(0, start_month.strftime("%Y-%m-%d"))
            end_date_entry.delete(0, tk.END)
            end_date_entry.insert(0, today.strftime("%Y-%m-%d"))
        elif p == "Yearly":
            start_year = today.replace(month=1, day=1)
            start_date_entry.delete(0, tk.END)
            start_date_entry.insert(0, start_year.strftime("%Y-%m-%d"))
            end_date_entry.delete(0, tk.END)
            end_date_entry.insert(0, today.strftime("%Y-%m-%d"))

        generate_report()

    period_cb.bind("<<ComboboxSelected>>", on_period_change)

    # ------------------------------------------
    # SUMMARY CARDS FRAME
    # ------------------------------------------
    cards_frame = tk.Frame(rep_win)
    cards_frame.pack(fill="x", padx=10, pady=5)

    def create_card(parent, title, default_val, color):
        frame = tk.Frame(
            parent, bg=color, relief="groove", bd=2, width=200, height=60
        )
        frame.pack_propagate(False)
        frame.pack(side=tk.LEFT, expand=True, fill="x", padx=5)

        tk.Label(
            frame, text=title, font=("Arial", 9, "bold"), fg="white", bg=color
        ).pack(pady=(5, 0))
        lbl_val = tk.Label(
            frame,
            text=default_val,
            font=("Arial", 14, "bold"),
            fg="white",
            bg=color,
        )
        lbl_val.pack()
        return lbl_val

    card_total_revenue = create_card(
        cards_frame, "Total Revenue", "₱0.00", "#2196F3"
    )
    card_tx_count = create_card(
        cards_frame, "Total Transactions", "0", "#4CAF50"
    )
    card_items_sold = create_card(
        cards_frame, "Items Sold", "0", "#FF9800"
    )
    card_avg_sale = create_card(
        cards_frame, "Avg Transaction", "₱0.00", "#9C27B0"
    )

    # ------------------------------------------
    # NOTEBOOK FOR TRANSACTION DETAILS & ITEM ANALYSIS
    # ------------------------------------------
    notebook = ttk.Notebook(rep_win)
    notebook.pack(fill="both", expand=True, padx=10, pady=5)

    tx_tab = ttk.Frame(notebook)
    items_tab = ttk.Frame(notebook)

    notebook.add(tx_tab, text="📄 Sales Transactions History")
    notebook.add(items_tab, text="📦 Top Sold Items Analysis")

    # Treeview for Transactions History
    tx_tree = ttk.Treeview(
        tx_tab,
        columns=(
            "ID",
            "Timestamp",
            "Cashier",
            "Items",
            "Total",
            "Paid",
            "Change",
        ),
        show="headings",
        height=10,
    )
    def sort_transactions(column, descending=False):
        """Sort the transaction rows by the selected column."""
        def sort_key(item):
            value = tx_tree.set(item, column)
            # Treeview values are strings; normalize them before comparison so
            # every sortable column has a useful, deterministic key.
            text_value = "" if value is None else str(value).strip()
            if column in ("ID", "Items"):
                try:
                    return int(text_value.replace(",", ""))
                except (TypeError, ValueError):
                    return -1
            if column in ("Total", "Paid", "Change"):
                try:
                    return float(
                        text_value.replace("₱", "").replace(",", "")
                    )
                except (TypeError, ValueError):
                    return 0.0
            if column == "Timestamp":
                try:
                    return datetime.strptime(text_value, "%Y-%m-%d %H:%M:%S")
                except (TypeError, ValueError):
                    return datetime.min
            return text_value.casefold()

        rows = tx_tree.get_children("")
        rows = sorted(rows, key=sort_key, reverse=descending)
        for position, item in enumerate(rows):
            tx_tree.move(item, "", position)
        tx_tree.heading(column, command=lambda: sort_transactions(column, not descending))

    tx_tree.heading("ID", text="Sale ID", command=lambda: sort_transactions("ID"))
    tx_tree.heading("Timestamp", text="Date & Time", command=lambda: sort_transactions("Timestamp"))
    tx_tree.heading("Cashier", text="Cashier", command=lambda: sort_transactions("Cashier"))
    tx_tree.heading("Items", text="Item Qty", command=lambda: sort_transactions("Items"))
    tx_tree.heading("Total", text="Total (₱)", command=lambda: sort_transactions("Total"))
    tx_tree.heading("Paid", text="Paid (₱)", command=lambda: sort_transactions("Paid"))
    tx_tree.heading("Change", text="Change (₱)", command=lambda: sort_transactions("Change"))

    tx_tree.column("ID", width=60, anchor="center")
    tx_tree.column("Timestamp", width=150, anchor="center")
    tx_tree.column("Cashier", width=120)
    tx_tree.column("Items", width=80, anchor="center")
    tx_tree.column("Total", width=100, anchor="e")
    tx_tree.column("Paid", width=100, anchor="e")
    tx_tree.column("Change", width=100, anchor="e")
    tx_tree.pack(fill="both", expand=True, side=tk.LEFT)

    tx_scroll = ttk.Scrollbar(
        tx_tab, orient="vertical", command=tx_tree.yview
    )
    tx_tree.configure(yscrollcommand=tx_scroll.set)
    tx_scroll.pack(side=tk.RIGHT, fill="y")

    # Treeview for Itemized Performance
    item_tree = ttk.Treeview(
        items_tab,
        columns=("Item Name", "Qty Sold", "Total Revenue"),
        show="headings",
        height=10,
    )
    item_tree.heading("Item Name", text="Item Name")
    item_tree.heading("Qty Sold", text="Units Sold")
    item_tree.heading("Total Revenue", text="Generated Revenue (₱)")

    item_tree.column("Item Name", width=300)
    item_tree.column("Qty Sold", width=120, anchor="center")
    item_tree.column("Total Revenue", width=150, anchor="e")
    item_tree.pack(fill="both", expand=True, side=tk.LEFT)

    item_scroll = ttk.Scrollbar(
        items_tab, orient="vertical", command=item_tree.yview
    )
    item_tree.configure(yscrollcommand=item_scroll.set)
    item_scroll.pack(side=tk.RIGHT, fill="y")

    # ------------------------------------------
    # DATA FETCHING AND REPORT GENERATION LOGIC
    # ------------------------------------------
    current_tx_rows = []

    def generate_report():
        nonlocal current_tx_rows
        s_date = start_date_entry.get().strip()
        e_date = end_date_entry.get().strip()

        # Input date validation
        try:
            start_dt = datetime.strptime(s_date, "%Y-%m-%d")
            end_dt = datetime.strptime(e_date, "%Y-%m-%d") + timedelta(
                days=1
            )  # Include full end date
        except ValueError:
            messagebox.showerror(
                "Invalid Date",
                "Please enter valid dates using YYYY-MM-DD format.",
                parent=rep_win,
            )
            return

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        # Build identical date/cashier conditions for transactions and item
        # analysis so every report section reflects the selected filters.
        conditions = []
        query_params = []
        if period_var.get() != "All Transactions":
            conditions.append("s.timestamp >= ? AND s.timestamp < ?")
            query_params.extend((
                start_dt.strftime("%Y-%m-%d %H:%M:%S"),
                end_dt.strftime("%Y-%m-%d %H:%M:%S"),
            ))
        selected_cashier = cashier_var.get().strip()
        if selected_cashier and selected_cashier != "All Cashiers":
            conditions.append("TRIM(COALESCE(s.cashier_name, '')) = ? COLLATE NOCASE")
            query_params.append(selected_cashier)
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""

        cursor.execute(
            f"""
            SELECT s.sale_id, s.timestamp, s.cashier_name, s.item_count,
                   s.total_amount, s.paid_amount, s.change_amount
            FROM sales AS s{where_clause}
            ORDER BY s.timestamp DESC, s.sale_id DESC
            """,
            query_params,
        )

        current_tx_rows = cursor.fetchall()

        # Clear existing tree data
        for row in tx_tree.get_children():
            tx_tree.delete(row)
        for row in item_tree.get_children():
            item_tree.delete(row)

        total_rev = 0.0
        total_items_sold = 0
        tx_count = len(current_tx_rows)

        for tx in current_tx_rows:
            sale_id, ts, cashier, count, total, paid, change = tx
            total_rev += total
            total_items_sold += count or 0

            tx_tree.insert(
                "",
                tk.END,
                values=(
                    sale_id,
                    ts,
                    cashier or "N/A",
                    count,
                    f"₱{total:.2f}",
                    f"₱{paid:.2f}",
                    f"₱{change:.2f}",
                ),
            )

        # Fetch item-level breakdown using the same active filters.
        item_where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        cursor.execute(
            f"""
            SELECT si.item_name, SUM(si.quantity) AS total_qty,
                   SUM(si.subtotal) AS total_sum
            FROM sale_items AS si
            JOIN sales AS s ON si.sale_id = s.sale_id
            {item_where_clause}
            GROUP BY si.item_name
            ORDER BY total_qty DESC
            """,
            query_params,
        )

        for item_row in cursor.fetchall():
            item_name, qty, sum_val = item_row
            item_tree.insert(
                "",
                tk.END,
                values=(item_name, qty, f"₱{sum_val:.2f}"),
            )

        conn.close()

        # Update Summary Cards
        avg_val = (total_rev / tx_count) if tx_count > 0 else 0.0
        card_total_revenue.config(text=f"₱{total_rev:,.2f}")
        card_tx_count.config(text=str(tx_count))
        card_items_sold.config(text=str(total_items_sold))
        card_avg_sale.config(text=f"₱{avg_val:,.2f}")

    tk.Button(
        filter_frame,
        text="🔍 Generate Report",
        command=generate_report,
        bg="#2196F3",
        fg="white",
        font=("Arial", 9, "bold"),
    ).grid(row=0, column=8, padx=10, pady=5)

    cashier_cb.bind("<<ComboboxSelected>>", lambda event: generate_report())

    # ------------------------------------------
    # ACTION & EXPORT BUTTONS
    # ------------------------------------------
    btn_bar = tk.Frame(rep_win)
    btn_bar.pack(fill="x", padx=10, pady=10)

    def view_selected_receipt():
        selected = tx_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Selection Required",
                "Please select a transaction to view receipt.",
                parent=rep_win,
            )
            return

        sale_id = tx_tree.item(selected[0])["values"][0]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT sale_id, timestamp, total_amount, paid_amount, change_amount, cashier_name, "
            "COALESCE(table_number, buzzer_number, '') FROM sales WHERE sale_id = ?",
            (sale_id,),
        )
        sale_info = cursor.fetchone()

        cursor.execute(
            "SELECT item_name, unit_price, quantity, subtotal FROM sale_items WHERE sale_id = ?",
            (sale_id,),
        )
        item_rows = cursor.fetchall()
        conn.close()

        if not sale_info:
            return

        sid, ts, total, paid, change, cashier, table_number = sale_info

        store_header = build_store_receipt_header()
        r_text = f"{store_header}\n"
        r_text += f"Transaction #: {sid}\n"
        r_text += f"Date: {ts}\n"
        r_text += f"Cashier: {cashier or 'N/A'}\n"
        if table_number:
            r_text += f"Table Number: {table_number}\n"
        r_text += f"{'-' * 42}\n"
        for item in item_rows:
            r_text += f"{item[0][:22]:<22} x{item[2]}  ₱{item[3]:.2f}\n"
        r_text += f"{'-' * 42}\n"
        r_text += f"Total:   ₱{total:.2f}\n"
        r_text += f"Paid:    ₱{paid:.2f}\n"
        r_text += f"Change:  ₱{change:.2f}\n"
        r_text += f"{'=' * 42}\n"

        rc_win = Toplevel(rep_win)
        rc_win.title(f"Receipt Details - #{sid}")
        rc_win.geometry("360x420")

        txt = scrolledtext.ScrolledText(
            rc_win, width=40, height=18, font=("Courier", 10)
        )
        txt.pack(padx=10, pady=10)
        txt.insert(tk.END, r_text)
        txt.config(state="disabled")

        detail_buttons = tk.Frame(rc_win)
        detail_buttons.pack(pady=(0, 10))
        tk.Button(
            detail_buttons,
            text="Reprint",
            command=lambda: print_receipt_text(r_text, rc_win),
            bg="#2196F3",
            fg="white",
            width=14,
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(detail_buttons, text="Close", command=rc_win.destroy, width=10).pack(
            side=tk.LEFT, padx=5
        )

    def export_to_csv():
        if not current_tx_rows:
            messagebox.showwarning(
                "No Data", "No transactions to export.", parent=rep_win
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="Export Sales Report",
            parent=rep_win,
        )

        if not file_path:
            return

        try:
            with open(
                file_path, mode="w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(
                    [
                        "Sale ID",
                        "Timestamp",
                        "Cashier",
                        "Item Count",
                        "Total Amount",
                        "Paid Amount",
                        "Change",
                    ]
                )
                for row in current_tx_rows:
                    writer.writerow(row)

            messagebox.showinfo(
                "Export Success",
                f"Sales report exported successfully to:\n{file_path}",
                parent=rep_win,
            )
        except Exception as e:
            messagebox.showerror(
                "Export Error", f"Failed to export report: {e}", parent=rep_win
            )

    tk.Button(
        btn_bar,
        text="📄 View Transaction Details",
        command=view_selected_receipt,
        bg="#673AB7",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        btn_bar,
        text="📥 Export Report as CSV",
        command=export_to_csv,
        bg="#4CAF50",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    def export_to_pdf():
        if not current_tx_rows:
            messagebox.showwarning(
                "No Data", "No transactions to export.", parent=rep_win
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            title="Export Sales Report as PDF",
            parent=rep_win,
        )
        if not file_path:
            return

        try:
            total_revenue = sum(float(row[4]) for row in current_tx_rows)
            item_count = sum(int(row[3] or 0) for row in current_tx_rows)

            def pdf_escape(text):
                text = str(text).replace("₱", "P")
                return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

            def pdf_text(x, y, size, text):
                return (
                    "BT\n"
                    f"/F1 {size} Tf\n"
                    f"1 0 0 1 {x} {y} Tm\n"
                    f"({pdf_escape(text)}) Tj\n"
                    "ET"
                )

            table_rows = []
            for row in current_tx_rows:
                sale_id, timestamp, cashier, quantity, total, paid, change = row
                table_rows.append([
                    str(sale_id)[:8],
                    str(timestamp)[:19],
                    str(cashier or 'N/A')[:12],
                    str(quantity or 0),
                    f"P{float(total):,.2f}",
                    f"P{float(paid):,.2f}",
                    f"P{float(change):,.2f}",
                ])

            rows_per_page = 20
            pages = [
                table_rows[start:start + rows_per_page]
                for start in range(0, len(table_rows), rows_per_page)
            ]

            objects = {
                1: "<< /Type /Catalog /Pages 2 0 R >>",
                3: "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            }

            page_ids = []
            for index, page_rows in enumerate(pages):
                page_id = 4 + index * 2
                content_id = page_id + 1
                page_ids.append(page_id)

                text_commands = [
                    pdf_text(50, 755, 16, "SALES REPORT SUMMARY"),
                    pdf_text(50, 735, 9, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"),
                    pdf_text(50, 720, 9, f"Period: {period_var.get()}"),
                    pdf_text(50, 705, 9, f"Cashier: {cashier_var.get()}"),
                    pdf_text(50, 685, 10, f"Transactions: {len(current_tx_rows)}  |  Items Sold: {item_count}  |  Total Revenue: P{total_revenue:,.2f}"),
                ]

                table_x = [50, 105, 260, 345, 380, 450, 520, 562]
                table_top = 640
                header_bottom = table_top - 22

                text_commands.append("0.88 0.88 0.88 rg")
                text_commands.append(
                    f"{table_x[0]} {header_bottom} {table_x[-1] - table_x[0]} 22 re f"
                )
                text_commands.append("0 0 0 rg")

                headers = ["Sale ID", "Timestamp", "Cashier", "Qty", "Total", "Paid", "Change"]
                header_y = header_bottom + 7
                for column, header in enumerate(headers):
                    text_commands.append(pdf_text(table_x[column] + 4, header_y, 8, header))

                row_height = 18
                row_count = len(page_rows)
                table_bottom = header_bottom - row_count * row_height

                for x in table_x:
                    text_commands.append(f"{x} {table_bottom} m {x} {table_top} l S")
                for row_index in range(row_count + 1):
                    y = header_bottom - row_index * row_height
                    text_commands.append(f"{table_x[0]} {y} m {table_x[-1]} {y} l S")

                for row_index, row in enumerate(page_rows):
                    y = header_bottom - (row_index + 1) * row_height + 5
                    for column, value in enumerate(row):
                        text_commands.append(pdf_text(table_x[column] + 4, y, 7, value))

                text_commands.append(pdf_text(50, 35, 8, f"Page {index + 1} of {len(pages)}"))

                content = "\n".join(text_commands)
                content_bytes = content.encode("latin-1", errors="replace")
                objects[content_id] = (
                    f"<< /Length {len(content_bytes)} >>\nstream\n"
                    + content
                    + "\nendstream"
                )

            kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
            objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"

            for index, page_id in enumerate(page_ids):
                content_id = page_id + 1
                objects[page_id] = (
                    f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                    f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>"
                )

            pdf = bytearray(b"%PDF-1.4\n")
            offsets = [0] * (max(objects) + 1)
            for object_id in range(1, max(objects) + 1):
                offsets[object_id] = len(pdf)
                pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
                pdf.extend(objects[object_id].encode("latin-1", errors="replace"))
                pdf.extend(b"\nendobj\n")

            xref_offset = len(pdf)
            max_object = max(objects)
            pdf.extend(f"xref\n0 {max_object + 1}\n".encode("ascii"))
            pdf.extend(b"0000000000 65535 f \n")
            for object_id in range(1, max_object + 1):
                pdf.extend(f"{offsets[object_id]:010d} 00000 n \n".encode("ascii"))
            pdf.extend(
                f"trailer\n<< /Size {max_object + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
            )

            with open(file_path, "wb") as pdf_file:
                pdf_file.write(pdf)

            messagebox.showinfo(
                "Export Success",
                f"Sales report exported successfully to:\n{file_path}",
                parent=rep_win,
            )
        except Exception as e:
            messagebox.showerror(
                "Export Error", f"Failed to export report: {e}", parent=rep_win
            )

    tk.Button(
        btn_bar,
        text="📄 Export as PDF",
        command=export_to_pdf,
        bg="#F44336",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        btn_bar,
        text="✖ Close",
        command=rep_win.destroy,
        width=10,
    ).pack(side=tk.RIGHT, padx=5)



    # Initial automatic fetch
    generate_report()
    
# ==========================================
# DATABASE SETUP & INITIALIZATION
# ==========================================
def hash_password(password: str) -> str:
    """Helper function for SHA-256 password hashing."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_supplier_ledger_entry(supplier_id, record_type, amount, description="", reference_no="", due_date=None, status="Open"):
    """Create a supplier-related account payable or receivable record."""
    if supplier_id is None:
        raise ValueError("supplier_id is required")

    kind = str(record_type or "").strip().upper()
    if kind not in {"AP", "AR", "ACCOUNT_PAYABLE", "ACCOUNT_RECEIVABLE"}:
        raise ValueError("record_type must be AP or AR")

    try:
        value = float(amount or 0.0)
    except (TypeError, ValueError):
        raise ValueError("amount must be numeric") from None

    table = "supplier_account_payables" if kind in {"AP", "ACCOUNT_PAYABLE"} else "supplier_account_receivables"
    conn = sqlite3.connect("users.db")
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"INSERT INTO {table} (supplier_id, reference_no, description, amount, transaction_date, due_date, status) VALUES (?, ?, ?, ?, date('now'), ?, ?)",
            (supplier_id, reference_no or "", description or "General entry", value, due_date or None, status or "Open"),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def ensure_store_settings_table():
    """Create the store settings table and a default row used by receipts."""
    conn = sqlite3.connect("users.db")
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS store_settings (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                store_name TEXT NOT NULL DEFAULT 'My Store',
                address TEXT NOT NULL DEFAULT '',
                vat_status TEXT NOT NULL DEFAULT 'VAT',
                tin_number TEXT NOT NULL DEFAULT ''
            )
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(store_settings)").fetchall()}
        if "tin_number" not in columns:
            conn.execute("ALTER TABLE store_settings ADD COLUMN tin_number TEXT NOT NULL DEFAULT ''")
        conn.execute(
            """
            INSERT OR IGNORE INTO store_settings (id, store_name, address, vat_status, tin_number)
            VALUES (1, 'My Store', '', 'VAT', '')
            """
        )
        conn.commit()
    finally:
        conn.close()


def get_store_settings():
    """Return the configured receipt store details."""
    ensure_store_settings_table()
    with sqlite3.connect("users.db") as conn:
        row = conn.execute(
            "SELECT store_name, address, vat_status, tin_number FROM store_settings WHERE id = 1"
        ).fetchone()
    if row is None:
        return {"store_name": "My Store", "address": "", "vat_status": "VAT", "tin_number": ""}
    store_name, address, vat_status, tin_number = row
    return {
        "store_name": store_name or "My Store",
        "address": address or "",
        "vat_status": (vat_status or "VAT").upper(),
        "tin_number": tin_number or "",
    }


def save_store_settings(store_name, address, vat_status, tin_number=""):
    """Persist the store name, address, VAT / Non-VAT option, and TIN."""
    cleaned_name = (store_name or "My Store").strip() or "My Store"
    cleaned_address = (address or "").strip()
    cleaned_vat = (vat_status or "VAT").strip().upper()
    if cleaned_vat not in {"VAT", "NON-VAT"}:
        cleaned_vat = "VAT"
    cleaned_tin = (tin_number or "").strip()
    ensure_store_settings_table()
    with sqlite3.connect("users.db") as conn:
        conn.execute(
            "UPDATE store_settings SET store_name = ?, address = ?, vat_status = ?, tin_number = ? WHERE id = 1",
            (cleaned_name, cleaned_address, cleaned_vat, cleaned_tin),
        )
        conn.commit()
    return get_store_settings()


def build_store_receipt_header():
    """Return the store header lines used on receipts and previews."""
    settings = get_store_settings()
    lines = []
    store_name = settings["store_name"]
    address = settings["address"].strip()
    vat_status = settings["vat_status"]
    tin_number = settings.get("tin_number", "").strip()

    lines.append(f"{store_name:^42}")
    if address:
        lines.append(f"{address:^42}")
    if tin_number:
        lines.append(f"TIN: {tin_number:^38}")
    lines.append(f"{vat_status:^42}")
    lines.append(f"{'=' * 42}")
    return "\n".join(lines)


def init_db():
    """Ensures database tables exist and seeds demo inventory, suppliers, and admin account."""
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Staff'
        )
    """)

    # Suppliers Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            contact_person TEXT,
            phone TEXT,
            email TEXT,
            address TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS supplier_delivery_records (
            delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            supplier_name TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity REAL NOT NULL DEFAULT 0,
            delivery_date DATE NOT NULL DEFAULT CURRENT_DATE,
            status TEXT NOT NULL DEFAULT 'Received',
            received_by TEXT,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id) ON DELETE CASCADE
        )
    """)

    # Supplier ledger tables for Account Payable and Account Receivable tracking.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS supplier_account_payables (
            ap_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            reference_no TEXT,
            description TEXT NOT NULL,
            amount REAL NOT NULL DEFAULT 0.0,
            transaction_date DATE NOT NULL DEFAULT CURRENT_DATE,
            due_date DATE,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS supplier_account_receivables (
            ar_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            reference_no TEXT,
            description TEXT NOT NULL,
            amount REAL NOT NULL DEFAULT 0.0,
            transaction_date DATE NOT NULL DEFAULT CURRENT_DATE,
            due_date DATE,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id) ON DELETE CASCADE
        )
    """)

    # Inventory Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            barcode TEXT UNIQUE,
            item_name TEXT NOT NULL,
            supplier_name TEXT,
            quantity INTEGER DEFAULT 0,
            price REAL DEFAULT 0.0,
            purchase_price REAL DEFAULT 0.0,
            unit TEXT NOT NULL DEFAULT 'pcs',
            image_path TEXT,
            picture_path TEXT,
            product_picture TEXT,
            product_photo TEXT
        )
    """)
    cursor.execute("PRAGMA table_info(inventory)")
    inventory_columns = {row[1] for row in cursor.fetchall()}
    if "purchase_price" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN purchase_price REAL DEFAULT 0.0")
    if "unit" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN unit TEXT NOT NULL DEFAULT 'pcs'")
    if "image_path" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN image_path TEXT")
    if "picture_path" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN picture_path TEXT")
    if "product_picture" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN product_picture TEXT")
    if "product_photo" not in inventory_columns:
        cursor.execute("ALTER TABLE inventory ADD COLUMN product_photo TEXT")

    # Sales Table (NEW: Tracks transactions for reporting)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT NOT NULL,
            sale_date DATE NOT NULL,
            timestamp DATETIME NOT NULL,
            total_items INTEGER DEFAULT 0,
            total_amount REAL DEFAULT 0.0,
            paid_amount REAL DEFAULT 0.0,
            change_amount REAL DEFAULT 0.0
        )
    """)

    # Ensure databases created with an older schema also have the timestamp column.
    cursor.execute("PRAGMA table_info(sales)")
    sales_columns = {column[1] for column in cursor.fetchall()}
    if "timestamp" not in sales_columns:
        cursor.execute("ALTER TABLE sales ADD COLUMN timestamp DATETIME")
    if "table_number" not in sales_columns:
        cursor.execute("ALTER TABLE sales ADD COLUMN table_number TEXT")

    # Dedicated timestamp table for sales report records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales_timestamps (
            timestamp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sale_id) REFERENCES sales (sale_id)
        )
    """)

    # Seed Default Admin Account
    default_admin = ("Frank", hash_password("123456"), "Admin")
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            default_admin,
        )
    else:
        cursor.execute(
            "SELECT 1 FROM users WHERE LOWER(username) = LOWER(?)",
            (default_admin[0],),
        )
        if cursor.fetchone() is None:
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                default_admin,
            )
        else:
            cursor.execute(
                "UPDATE users SET password = ?, role = 'Admin' WHERE LOWER(username) = LOWER(?)",
                (default_admin[1], default_admin[0]),
            )

    # Seed Sample Suppliers if empty
    cursor.execute("SELECT COUNT(*) FROM suppliers")
    if cursor.fetchone()[0] == 0:
        sample_suppliers = [
            ("TechCorp", "John Smith", "555-0192", "john@techcorp.com", "123 Tech Lane"),
            ("DisplayInc", "Sarah Connor", "555-0143", "sarah@displayinc.com", "456 Screen Blvd"),
            ("CableMax", "Alex Mercer", "555-0188", "alex@cablemax.com", "789 Wire Rd"),
        ]
        cursor.executemany(
            "INSERT INTO suppliers (name, contact_person, phone, email, address) VALUES (?, ?, ?, ?, ?)",
            sample_suppliers,
        )

    # Seed Sample Inventory Data if empty
    cursor.execute("SELECT COUNT(*) FROM inventory")
    if cursor.fetchone()[0] == 0:
        sample_items = [
            ("1001", "Wireless Mouse", "TechCorp", 50, 24.99),
            ("1002", "Mechanical Keyboard", "TechCorp", 30, 79.99),
            ("1003", "27-inch Monitor", "DisplayInc", 15, 199.50),
            ("1004", "USB-C Cable", "CableMax", 100, 9.99),
        ]
        cursor.executemany(
            "INSERT INTO inventory (barcode, item_name, supplier_name, quantity, price) VALUES (?, ?, ?, ?, ?)",
            sample_items,
        )

    conn.commit()
    conn.close()
    ensure_store_settings_table()


# ==========================================
# PRINTING & FILE SAVING HELPERS
# ==========================================
def save_receipt_file(r_text, cart, total, paid, change, target_dir):
    """Saves both raw text and PDF versions of the receipt to a specified directory."""
    os.makedirs(target_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt_filename = os.path.join(target_dir, f"Receipt_{timestamp}.txt")
    pdf_filename = os.path.join(target_dir, f"Receipt_{timestamp}.pdf")

    # 1. Save Text File
    with open(txt_filename, "w", encoding="utf-8") as f:
        f.write(r_text)

    # 2. Save PDF File (if reportlab is installed)
    if SimpleDocTemplate:
        try:
            doc = SimpleDocTemplate(pdf_filename, pagesize=letter)
            styles = getSampleStyleSheet()
            elements = []

            title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], alignment=1)
            elements.append(Paragraph("STORE RECEIPT", title_style))
            elements.append(Spacer(1, 10))

            meta_text = f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            elements.append(Paragraph(meta_text, styles["Normal"]))
            elements.append(Spacer(1, 10))

            table_data = [["Item Name", "Qty", "Price (₱)", "Subtotal (₱)"]]
            for item in cart:
                sub = item["price"] * item["qty"]
                table_data.append([item["name"], str(item["qty"]), f"{item['price']:.2f}", f"{sub:.2f}"])

            table_data.append(["", "", "Total:", f"{total:.2f}"])
            table_data.append(["", "", "Paid:", f"{paid:.2f}"])
            table_data.append(["", "", "Change:", f"{change:.2f}"])

            t = Table(table_data, colWidths=[200, 50, 80, 80])
            t.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                    ("GRID", (0, 0), (-1, -4), 1, colors.black),
                    ("LINEABOVE", (2, -3), (-1, -3), 1, colors.black),
                ])
            )
            elements.append(t)
            elements.append(Spacer(1, 15))
            elements.append(Paragraph("Thank you for your purchase!", title_style))

            doc.build(elements)
        except Exception as e:
            print(f"PDF generation failed: {e}")

    return txt_filename


def send_to_printer(file_path):
    """Sends receipt file directly to default system printer across platforms."""
    sys_name = platform.system()
    try:
        if sys_name == "Windows":
            os.startfile(file_path, "print")
        elif sys_name == "Darwin":  # macOS
            subprocess.run(["lpr", file_path], check=True)
        else:  # Linux / Unix
            subprocess.run(["lp", file_path], check=True)
        return True
    except Exception as e:
        messagebox.showerror("Printing Error", f"Unable to print: {e}")
        return False



# ==========================================
# INVENTORY MANAGEMENT MODULE (WITH STOCK MONITORING)
# ==========================================
def open_inventory_window(parent=None, current_user_role="Admin"):
    inv_win = Toplevel(parent) if parent else Toplevel()
    inv_win.title(f"Inventory Management Module - Logged in as: {current_user_role}")
    inv_win.geometry("900x640")

    tk.Label(inv_win, text="📦 Master Inventory & Stock Monitor", font=("Arial", 14, "bold")).pack(pady=8)

    # ------------------------------------------
    # STOCK MONITORING SUMMARY CARDS & FILTER BAR
    # ------------------------------------------
    monitor_frame = tk.Frame(inv_win, bg="#f0f0f0", bd=1, relief="solid")
    monitor_frame.pack(fill="x", padx=10, pady=5)

    lbl_out_stock = tk.Label(
        monitor_frame, 
        text="❌ Out of Stock: 0", 
        font=("Arial", 11, "bold"), 
        fg="#B71C1C", 
        bg="#FFCDD2", 
        padx=10, 
        pady=5
    )
    lbl_out_stock.pack(side=tk.LEFT, expand=True, fill="both", padx=2, pady=2)

    lbl_low_stock = tk.Label(
        monitor_frame, 
        text="⚠️ Low Stock Warning: 0", 
        font=("Arial", 11, "bold"), 
        fg="#E65100", 
        bg="#FFF9C4", 
        padx=10, 
        pady=5
    )
    lbl_low_stock.pack(side=tk.LEFT, expand=True, fill="both", padx=2, pady=2)

    # Filter & Threshold Controls
    filter_frame = tk.Frame(inv_win)
    filter_frame.pack(fill="x", padx=10, pady=5)

    tk.Label(filter_frame, text="🔍 Search:").pack(side=tk.LEFT, padx=(5, 2))
    search_var = tk.StringVar()
    search_entry = tk.Entry(filter_frame, textvariable=search_var, width=25)
    search_entry.pack(side=tk.LEFT, padx=5)

    tk.Label(filter_frame, text="Filter View:").pack(side=tk.LEFT, padx=(15, 2))
    stock_filter_var = tk.StringVar(value="All Items")
    filter_cb = ttk.Combobox(
        filter_frame, 
        textvariable=stock_filter_var, 
        values=["All Items", "Low Stock Only", "Out of Stock Only", "Top 10 Salable Items"], 
        state="readonly", 
        width=16
    )
    filter_cb.pack(side=tk.LEFT, padx=5)

    tk.Label(filter_frame, text="Low Stock Threshold:").pack(side=tk.LEFT, padx=(15, 2))
    threshold_var = tk.StringVar(value="5")
    threshold_spin = tk.Spinbox(filter_frame, from_=1, to=100, textvariable=threshold_var, width=5)
    threshold_spin.pack(side=tk.LEFT, padx=5)

 # ==========================================
# INVENTORY MANAGEMENT MODULE (WITH STOCK MONITORING & ITEM VALUE)
# ==========================================
def open_inventory_window(parent=None, current_user_role="Admin"):
    inv_win = Toplevel(parent) if parent else Toplevel()
    inv_win.title(f"Inventory Management Module - Logged in as: {current_user_role}")
    inv_win.geometry("980x640")

    tk.Label(inv_win, text="📦 Master Inventory & Stock Monitor", font=("Arial", 14, "bold")).pack(pady=8)

    # ------------------------------------------
    # STOCK MONITORING SUMMARY CARDS & TOTAL VALUE
    # ------------------------------------------
    monitor_frame = tk.Frame(inv_win, bg="#f0f0f0", bd=1, relief="solid")
    monitor_frame.pack(fill="x", padx=10, pady=5)

    lbl_out_stock = tk.Label(
        monitor_frame, 
        text="❌ Out of Stock: 0", 
        font=("Arial", 11, "bold"), 
        fg="#B71C1C", 
        bg="#FFCDD2", 
        padx=10, 
        pady=5
    )
    lbl_out_stock.pack(side=tk.LEFT, expand=True, fill="both", padx=2, pady=2)

    lbl_low_stock = tk.Label(
        monitor_frame, 
        text="⚠️ Low Stock Warning: 0", 
        font=("Arial", 11, "bold"), 
        fg="#E65100", 
        bg="#FFF9C4", 
        padx=10, 
        pady=5
    )
    lbl_low_stock.pack(side=tk.LEFT, expand=True, fill="both", padx=2, pady=2)

    lbl_total_val = tk.Label(
        monitor_frame, 
        text="💰 Total Inventory Value: ₱0.00", 
        font=("Arial", 11, "bold"), 
        fg="#1B5E20", 
        bg="#C8E6C9", 
        padx=10, 
        pady=5
    )
    lbl_total_val.pack(side=tk.LEFT, expand=True, fill="both", padx=2, pady=2)

    # Filter & Threshold Controls
    filter_frame = tk.Frame(inv_win)
    filter_frame.pack(fill="x", padx=10, pady=5)

    tk.Label(filter_frame, text="🔍 Search:").pack(side=tk.LEFT, padx=(5, 2))
    search_var = tk.StringVar()
    search_entry = tk.Entry(filter_frame, textvariable=search_var, width=25)
    search_entry.pack(side=tk.LEFT, padx=5)

    tk.Label(filter_frame, text="Filter View:").pack(side=tk.LEFT, padx=(15, 2))
    stock_filter_var = tk.StringVar(value="All Items")
    filter_cb = ttk.Combobox(
        filter_frame, 
        textvariable=stock_filter_var, 
        values=["All Items", "Low Stock Only", "Out of Stock Only"], 
        state="readonly", 
        width=16
    )
    filter_cb.pack(side=tk.LEFT, padx=5)

    tk.Label(filter_frame, text="Low Stock Threshold:").pack(side=tk.LEFT, padx=(15, 2))
    threshold_var = tk.StringVar(value="5")
    threshold_spin = tk.Spinbox(filter_frame, from_=1, to=100, textvariable=threshold_var, width=5)
    threshold_spin.pack(side=tk.LEFT, padx=5)

    # ------------------------------------------
    # INVENTORY TABLE WITH COLOR TAGS & ITEM VALUE
    # ------------------------------------------
    tree = ttk.Treeview(
        inv_win,
        columns=("ID", "Barcode", "Item Name", "Supplier", "Stock Qty", "Unit", "Purchase Price (₱)", "Price (₱)", "Item Value (₱)", "Product Photo", "Status"),
        show="headings",
        height=13,
    )
    tree.heading("ID", text="Item ID")
    tree.heading("Barcode", text="Barcode")
    tree.heading("Item Name", text="Item Name")
    tree.heading("Supplier", text="Supplier")
    tree.heading("Stock Qty", text="In Stock")
    tree.heading("Unit", text="Unit")
    tree.heading("Price (₱)", text="Unit Price (₱)")
    tree.heading("Purchase Price (₱)", text="Purchase Cost (₱)")
    tree.heading("Item Value (₱)", text="Total Value (₱)")
    tree.heading("Product Photo", text="Product Photo")
    tree.heading("Status", text="Stock Status")

    tree.column("ID", width=50, anchor="center")
    tree.column("Barcode", width=110)
    tree.column("Item Name", width=180)
    tree.column("Supplier", width=130)
    tree.column("Stock Qty", width=70, anchor="center")
    tree.column("Unit", width=70, anchor="center")
    tree.column("Price (₱)", width=90, anchor="e")
    tree.column("Purchase Price (₱)", width=105, anchor="e")
    tree.column("Item Value (₱)", width=110, anchor="e")
    tree.column("Product Photo", width=180)
    tree.column("Status", width=110, anchor="center")
    tree.pack(padx=10, pady=5, fill="both", expand=True)

    # Configure Color Tags for Treeview Rows
    tree.tag_configure("out_of_stock", background="#FFCDD2", foreground="#900C3F")  # Soft Red
    tree.tag_configure("low_stock", background="#FFF9C4", foreground="#7D6608")     # Soft Yellow
    tree.tag_configure("normal_stock", background="white", foreground="black")

    def fetch_inventory():
        for row in tree.get_children():
            tree.delete(row)

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        q = search_var.get().strip().lower()
        view_filter = stock_filter_var.get()

        try:
            threshold = int(threshold_var.get().strip())
        except ValueError:
            threshold = 5

        cursor.execute("SELECT item_id, barcode, item_name, supplier_name, quantity, purchase_price, price, unit, image_path, picture_path, product_picture, product_photo FROM inventory")
        rows = cursor.fetchall()
        top_salable_ids = None
        if view_filter == "Top 10 Salable Items":
            # Sales records contain receipt item lines; sum their sold quantities.
            try:
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sale_items'")
                if cursor.fetchone():
                    cursor.execute("SELECT item_id, SUM(quantity) AS sold FROM sale_items GROUP BY item_id ORDER BY sold DESC LIMIT 10")
                    top_salable_ids = {row[0] for row in cursor.fetchall()}
                else:
                    top_salable_ids = set()
            except sqlite3.Error:
                top_salable_ids = set()
        conn.close()

        out_count = 0
        low_count = 0
        total_inventory_value = 0.0

        for item in rows:
            item_id, bcode, name, supplier, qty, purchase_price, price, unit, image_path, picture_path, product_picture, product_photo = item
            product_image = product_photo or image_path or picture_path or product_picture or "N/A"

            # Calculate Item Value
            item_value = qty * price
            total_inventory_value += item_value

            # Determine Stock Status
            if qty <= 0:
                out_count += 1
                status_str = "❌ Out of Stock"
                row_tag = "out_of_stock"
            elif qty <= threshold:
                low_count += 1
                status_str = f"⚠️ Low ({qty} left)"
                row_tag = "low_stock"
            else:
                status_str = "✅ In Stock"
                row_tag = "normal_stock"

            # Apply Dropdown Filter Criteria
            if view_filter == "Out of Stock Only" and qty > 0:
                continue
            if view_filter == "Low Stock Only" and (qty == 0 or qty > threshold):
                continue
            if view_filter == "Top 10 Salable Items" and item_id not in top_salable_ids:
                continue

            # Search Filter
            if not q or any(q in str(col).lower() for col in (item_id, bcode, name, supplier, qty, purchase_price, price, item_value, product_image) if col):
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        item_id,
                        bcode or "N/A",
                        name,
                        supplier or "N/A",
                        qty,
                        (unit or "pcs").strip(),
                        f"₱{purchase_price:.2f}",
                        f"₱{price:.2f}",
                        f"₱{item_value:.2f}",
                        product_image if product_image and product_image != "N/A" else "No image",
                        status_str,
                    ),
                    tags=(row_tag,),
                )

        # Update KPI Summary Cards
        lbl_out_stock.config(text=f"❌ Out of Stock: {out_count}")
        lbl_low_stock.config(text=f"⚠️ Low Stock Warning (≤{threshold}): {low_count}")
        lbl_total_val.config(text=f"💰 Total Inventory Value: ₱{total_inventory_value:,.2f}")

    # Bind Triggers to Update Table Automatically
    search_var.trace_add("write", lambda *args: fetch_inventory())
    stock_filter_var.trace_add("write", lambda *args: fetch_inventory())
    threshold_var.trace_add("write", lambda *args: fetch_inventory())

    def get_supplier_list():
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM suppliers")
        suppliers = [r[0] for r in cursor.fetchall()]
        conn.close()
        return suppliers if suppliers else ["N/A"]

    def add_item_dialog():
        if current_user_role != "Admin":
            messagebox.showerror("Access Denied", "Permission Denied: Admin access required to add inventory items.")
            return

        add_win = Toplevel(inv_win)
        add_win.title("Add New Inventory Item")
        add_win.geometry("400x650")

        tk.Label(add_win, text="Barcode:").pack(pady=2)
        barcode_frame = tk.Frame(add_win)
        barcode_frame.pack()
        ent_bcode = tk.Entry(barcode_frame, width=23)
        ent_bcode.pack(side=tk.LEFT, padx=(0, 5))
        barcode_status = tk.Label(
            add_win,
            text="Click Scan, then scan with a USB/HID barcode scanner.",
            fg="#555555",
        )
        barcode_status.pack(pady=(2, 4))

        def capture_inventory_barcode(event=None):
            """Use the scanner's keyboard input, typically terminated by Enter."""
            code = ent_bcode.get().strip()
            if code:
                ent_bcode.delete(0, tk.END)
                ent_bcode.insert(0, code)
                barcode_status.config(text=f"Barcode captured: {code}", fg="#2E7D32")
                ent_name.focus_set()
            return "break"

        def start_inventory_barcode_scan():
            barcode_status.config(text="Ready to scan a barcode…", fg="#1565C0")
            ent_bcode.focus_set()
            ent_bcode.select_range(0, tk.END)

        tk.Button(
            barcode_frame,
            text="📷 Scan Barcode",
            command=start_inventory_barcode_scan,
        ).pack(side=tk.LEFT)
        ent_bcode.bind("<Return>", capture_inventory_barcode)

        tk.Label(add_win, text="Item Name:").pack(pady=2)
        ent_name = tk.Entry(add_win, width=30)
        ent_name.pack()

        tk.Label(add_win, text="Supplier:").pack(pady=2)
        suppliers = get_supplier_list()
        cb_supplier = ttk.Combobox(add_win, values=suppliers, width=28)
        if suppliers:
            cb_supplier.current(0)
        cb_supplier.pack()

        tk.Label(add_win, text="Initial Stock Quantity:").pack(pady=2)
        ent_qty = tk.Entry(add_win, width=30)
        ent_qty.pack()

        tk.Label(add_win, text="Unit:").pack(pady=2)
        unit_var = tk.StringVar(value="pcs")
        unit_combo = ttk.Combobox(add_win, textvariable=unit_var, values=("pcs", "kgs", "packs", "cms", "Specify"), state="normal", width=28)
        unit_combo.current(0)
        unit_combo.pack()
        custom_unit_entry = tk.Entry(add_win, width=30)

        def update_custom_unit_visibility(*args):
            if unit_var.get().strip().casefold() == "specify":
                tk.Label(add_win, text="Specify Unit:").pack(pady=(6, 2))
                custom_unit_entry.pack()
                custom_unit_entry.focus_set()
            else:
                custom_unit_entry.pack_forget()

        unit_var.trace_add("write", update_custom_unit_visibility)

        tk.Label(add_win, text="Unit Price (₱):").pack(pady=2)
        ent_price = tk.Entry(add_win, width=30)
        ent_price.pack()

        tk.Label(add_win, text="Purchase Price / Unit Cost (₱):").pack(pady=2)
        ent_purchase_price = tk.Entry(add_win, width=30)
        ent_purchase_price.pack()

        tk.Label(add_win, text="Product Picture (optional):").pack(pady=2)
        image_path_var = tk.StringVar()
        image_entry = tk.Entry(add_win, textvariable=image_path_var, width=30)
        image_entry.pack()

        preview_label = tk.Label(
            add_win,
            text="No image selected",
            width=30,
            height=3,
            relief="groove",
            anchor="center",
            bg="#f7f7f7",
        )
        preview_label.pack(pady=(6, 0))

        def display_picture(path):
            path = (path or "").strip()
            if path and os.path.isfile(path):
                preview_label.config(text="Image selected")
                if Image is not None and ImageTk is not None:
                    try:
                        with Image.open(path) as preview_image:
                            preview_image.thumbnail((110, 110))
                            if preview_image.mode not in ("RGB", "RGBA"):
                                preview_image = preview_image.convert("RGBA")
                            tk_photo = ImageTk.PhotoImage(preview_image)
                            preview_label.configure(image=tk_photo, text="")
                            preview_label.image = tk_photo
                            return
                    except Exception:
                        pass
                preview_label.configure(image="", text="Image ready")
                preview_label.image = None
                return

            preview_label.configure(image="", text="No image selected")
            preview_label.image = None

        def browse_image():
            file_path = filedialog.askopenfilename(
                title="Select Product Picture",
                filetypes=[
                    ("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                    ("All Files", "*.*"),
                ],
            )
            if file_path:
                image_path_var.set(file_path)
                display_picture(file_path)

        tk.Button(add_win, text="Browse Image", command=browse_image, width=15).pack(pady=(4, 8))

        def save_item():
            bcode = ent_bcode.get().strip() or None
            name = ent_name.get().strip()
            supplier = cb_supplier.get().strip() or "N/A"
            image_path = image_path_var.get().strip() or None

            if not name:
                messagebox.showerror("Error", "Item Name is required.")
                return

            try:
                qty = int(ent_qty.get().strip() or 0)
                unit = unit_var.get().strip()
                if unit.casefold() == "specify":
                    unit = custom_unit_entry.get().strip()
                if not unit:
                    raise ValueError("Unit is required")
                price = float(ent_price.get().strip() or 0.0)
                purchase_price = float(ent_purchase_price.get().strip() or 0.0)
            except ValueError:
                messagebox.showerror("Error", "Quantity must be an integer and Price must be a number.")
                return

            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO inventory (barcode, item_name, supplier_name, quantity, price, purchase_price, unit, image_path, picture_path, product_picture, product_photo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (bcode, name, supplier, qty, price, purchase_price, unit, image_path, image_path, image_path, image_path),
                )
                conn.commit()
                fetch_inventory()
                add_win.destroy()
                messagebox.showinfo("Success", f"Item '{name}' added to inventory!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Barcode already exists. Please use a unique barcode.")
            finally:
                conn.close()

        btn_frame = tk.Frame(add_win)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Update Inventory", command=save_item, bg="#4CAF50", fg="white", width=18).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Cancel", command=add_win.destroy, width=12).pack(side=tk.LEFT, padx=5)

    def edit_item_dialog():
        if current_user_role != "Admin":
            messagebox.showerror("Access Denied", "Permission Denied: Admin access required to edit inventory.")
            return

        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select an item to edit.")
            return

        vals = tree.item(selected[0])["values"]
        item_id = vals[0]

        e_win = Toplevel(inv_win)
        e_win.title(f"Edit Inventory Item #{item_id}")
        e_win.geometry("640x540")
        e_win.minsize(560, 500)

        edit_body = tk.Frame(e_win)
        edit_body.pack(fill="both", expand=True, padx=10, pady=10)

        photo_frame = tk.LabelFrame(edit_body, text="Product Photo")
        photo_frame.pack(side=tk.LEFT, fill="y", padx=(0, 12), pady=2)

        thumbnail_box = tk.Frame(
            photo_frame, width=210, height=210, bg="#f7f7f7",
            relief="groove", bd=1,
        )
        thumbnail_box.pack(padx=8, pady=8)
        thumbnail_box.pack_propagate(False)
        picture_preview = tk.Label(
            thumbnail_box,
            text="No image",
            anchor="center",
            bg="#f7f7f7",
        )
        picture_preview.pack(fill="both", expand=True)
        tk.Button(
            photo_frame,
            text="View Saved Photo",
            command=lambda: open_saved_product_image_window(item_id, e_win),
            width=16,
        ).pack(padx=8, pady=(0, 8))

        edit_fields = tk.Frame(edit_body)
        edit_fields.pack(side=tk.LEFT, fill="both", expand=True)

        tk.Label(edit_fields, text="Item Details", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 6))

        tk.Label(edit_fields, text="Barcode:").pack(anchor="w", pady=2)
        ent_bcode = tk.Entry(edit_fields, width=30)
        ent_bcode.insert(0, vals[1] if vals[1] != "N/A" else "")
        ent_bcode.pack(anchor="w")

        tk.Label(edit_fields, text="Item Name:").pack(anchor="w", pady=2)
        ent_name = tk.Entry(edit_fields, width=30)
        ent_name.insert(0, vals[2])
        ent_name.pack(anchor="w")

        tk.Label(edit_fields, text="Supplier:").pack(anchor="w", pady=2)
        suppliers = get_supplier_list()
        cb_supplier = ttk.Combobox(edit_fields, values=suppliers, width=28)
        cb_supplier.set(vals[3])
        cb_supplier.pack(anchor="w")

        tk.Label(edit_fields, text="Stock Quantity:").pack(anchor="w", pady=2)
        ent_qty = tk.Entry(edit_fields, width=30)
        ent_qty.insert(0, str(vals[4]))
        ent_qty.pack(anchor="w")

        tk.Label(edit_fields, text="Unit:").pack(anchor="w", pady=2)
        unit_var = tk.StringVar(value=(vals[5] if len(vals) > 5 and str(vals[5]).strip() else "pcs"))
        unit_combo = ttk.Combobox(edit_fields, textvariable=unit_var, values=("pcs", "kgs", "packs", "cms", "Specify"), state="normal", width=28)
        unit_combo.pack(anchor="w")

        tk.Label(edit_fields, text="Unit Price (₱):").pack(anchor="w", pady=2)
        ent_price = tk.Entry(edit_fields, width=30)
        ent_price.insert(0, str(vals[6]).replace("₱", "").replace(",", ""))
        ent_price.pack(anchor="w")

        tk.Label(edit_fields, text="Purchase Price / Unit Cost (₱):").pack(anchor="w", pady=2)
        ent_purchase_price = tk.Entry(edit_fields, width=30)
        ent_purchase_price.pack(anchor="w")

        conn = sqlite3.connect("users.db")
        purchase_row = conn.execute(
            "SELECT purchase_price, image_path, product_photo, picture_path, product_picture FROM inventory WHERE item_id=?",
            (item_id,),
        ).fetchone()
        conn.close()

        existing_image = ""
        if purchase_row:
            existing_image = purchase_row[2] or purchase_row[1] or purchase_row[3] or purchase_row[4] or ""
        ent_purchase_price.insert(0, str((purchase_row[0] if purchase_row else 0.0) or 0.0))

        tk.Label(edit_fields, text="Product Photo:").pack(anchor="w", pady=2)
        image_path_var = tk.StringVar(value=existing_image)
        image_entry = tk.Entry(edit_fields, textvariable=image_path_var, width=30)
        image_entry.pack(anchor="w")

        def display_picture(path):
            path = (path or "").strip()
            if path and os.path.isfile(path):
                try:
                    # Import Pillow's image class locally; the module-level
                    # ``Image`` name is also used by this file's image helper.
                    from PIL import Image as PILImage, ImageTk as PILImageTk

                    with PILImage.open(path) as preview_image:
                        if preview_image.mode not in ("RGB", "RGBA"):
                            preview_image = preview_image.convert("RGBA")
                        preview_image.thumbnail((190, 190))
                        tk_photo = PILImageTk.PhotoImage(preview_image)
                    picture_preview.configure(image=tk_photo, text="")
                    picture_preview.image = tk_photo
                    if not hasattr(e_win, "_photo_cache"):
                        e_win._photo_cache = {}
                    e_win._photo_cache[path] = tk_photo
                    return
                except Exception:
                    pass
                picture_preview.configure(image="", text="Image file")
                picture_preview.image = None
                return

            # The saved image may be stored in product_photos as a BLOB,
            # even when its original file path is missing or no longer valid.
            try:
                saved_photo = load_product_photo_display(
                    item_id, picture_preview, img_size=(190, 190)
                )
                if saved_photo is not None:
                    return
            except (sqlite3.Error, OSError, ValueError):
                pass
            picture_preview.configure(image="", text="No image")
            picture_preview.image = None

        image_path_var.trace_add(
            "write",
            lambda *_: display_picture(image_path_var.get().strip()),
        )
        display_picture(image_path_var.get().strip())

        def browse_image():
            file_path = filedialog.askopenfilename(
                title="Select Product Picture",
                filetypes=[
                    ("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                    ("All Files", "*.*"),
                ],
            )
            if file_path:
                image_path_var.set(file_path)
                display_picture(file_path)

        image_buttons = tk.Frame(edit_fields)
        image_buttons.pack(pady=(6, 8))

        tk.Button(
            image_buttons,
            text="Browse From File",
            command=browse_image,
            width=15,
        ).pack(side=tk.LEFT, padx=3)

        def save_image():
            selected_image = image_path_var.get().strip()
            if not selected_image:
                messagebox.showwarning(
                    "Image Required",
                    "Browse from a file and select an image first.",
                    parent=e_win,
                )
                return

            selected_image = os.path.abspath(os.path.expanduser(selected_image))
            if not os.path.isfile(selected_image):
                messagebox.showerror(
                    "File Not Found",
                    "The selected image file does not exist.",
                    parent=e_win,
                )
                return

            conn = sqlite3.connect("users.db")
            try:
                conn.execute(
                    "UPDATE inventory SET image_path=?, picture_path=?, product_picture=?, product_photo=? WHERE item_id=?",
                    (selected_image, selected_image, selected_image, selected_image, item_id),
                )
                conn.commit()
                image_path_var.set(selected_image)
                display_picture(selected_image)
                e_win.update_idletasks()
                fetch_inventory()
                messagebox.showinfo(
                    "Success", "Item photo updated successfully.", parent=e_win
                )
            finally:
                conn.close()

        tk.Button(
            image_buttons,
            text="Save Photo",
            command=save_image,
            bg="#4CAF50",
            fg="white",
            width=12,
        ).pack(side=tk.LEFT, padx=3)

        def update_item():
            bcode = ent_bcode.get().strip() or None
            name = ent_name.get().strip()
            supplier = cb_supplier.get().strip()
            image_path = image_path_var.get().strip() or None

            if not name:
                messagebox.showerror("Error", "Item Name is required.")
                return

            try:
                qty = int(ent_qty.get().strip())
                unit = unit_var.get().strip()
                if unit.casefold() == "specify":
                    unit = ""
                if not unit:
                    raise ValueError("Unit is required")
                price = float(ent_price.get().strip())
                purchase_price = float(ent_purchase_price.get().strip())
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric value for stock or price.")
                return

            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "UPDATE inventory SET barcode=?, item_name=?, supplier_name=?, quantity=?, price=?, purchase_price=?, unit=?, image_path=?, picture_path=?, product_picture=?, product_photo=? WHERE item_id=?",
                    (bcode, name, supplier, qty, price, purchase_price, unit, image_path, image_path, image_path, image_path, item_id),
                )
                conn.commit()
                fetch_inventory()
                e_win.destroy()
                messagebox.showinfo("Success", "Inventory item updated!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Barcode already exists on another item.")
            finally:
                conn.close()

        tk.Button(
            edit_fields,
            text="Update Database",
            command=update_item,
            bg="#ff9800",
            fg="white",
            width=18,
        ).pack(pady=(12, 0))

    def delete_item():
        if current_user_role != "Admin":
            messagebox.showerror("Access Denied", "Permission Denied: Admin access required to delete items.")
            return

        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select an item to delete.")
            return

        vals = tree.item(selected[0])["values"]
        item_id, name = vals[0], vals[2]

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{name}' (ID: {item_id})?"):
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("DELETE FROM inventory WHERE item_id=?", (item_id,))
            conn.commit()
            conn.close()

            fetch_inventory()
            messagebox.showinfo("Success", f"Item '{name}' deleted successfully.")

    def print_all_inventory_records():
        """Show a printable inventory report with all current inventory records."""
        conn = sqlite3.connect("users.db")
        try:
            rows = conn.execute(
                """
                SELECT item_id, barcode, item_name, supplier_name, quantity, price, purchase_price
                FROM inventory
                ORDER BY item_name COLLATE NOCASE ASC, item_id ASC
                """
            ).fetchall()
        finally:
            conn.close()

        report_lines = [
            "INVENTORY REPORT",
            "=" * 90,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"{'ID':<6} {'Barcode':<18} {'Item Name':<28} {'Supplier':<18} {'Stock':>8} {'Unit Price':>12} {'Cost':>12} {'Value':>12}",
            "-" * 90,
        ]

        total_value = 0.0
        for item_id, barcode, item_name, supplier_name, quantity, price, purchase_price in rows:
            qty = int(quantity or 0)
            price_val = float(price or 0.0)
            cost_val = float(purchase_price or 0.0)
            item_value = qty * price_val
            total_value += item_value
            report_lines.append(
                f"{item_id:<6} {str(barcode or 'N/A'):<18} {str(item_name or 'N/A'):<28} {str(supplier_name or 'N/A'):<18} {qty:>8} {price_val:>11.2f} {cost_val:>11.2f} {item_value:>11.2f}"
            )

        report_lines.extend([
            "-" * 90,
            f"Total Inventory Items: {len(rows)}",
            f"Total Inventory Value: ₱{total_value:,.2f}",
            "",
            "End of Report",
        ])
        report_text = "\n".join(report_lines)

        print_win = Toplevel(inv_win)
        print_win.title("Inventory Print Preview")
        print_win.geometry("1100x620")

        txt = scrolledtext.ScrolledText(print_win, width=150, height=32, font=("Courier New", 9))
        txt.pack(fill="both", expand=True, padx=10, pady=(10, 5))
        txt.insert(tk.END, report_text)
        txt.config(state="disabled")

        button_bar = tk.Frame(print_win)
        button_bar.pack(pady=(0, 10))
        tk.Button(
            button_bar,
            text="🖨️ Print Report",
            command=lambda: print_receipt_text(report_text, print_win),
            bg="#4CAF50",
            fg="white",
            width=15,
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(
            button_bar,
            text="💾 Save as TXT",
            command=lambda: (
                (lambda path: (
                    open(path, "w", encoding="utf-8").write(report_text),
                    messagebox.showinfo("Saved", f"Inventory report saved to:\n{path}", parent=print_win),
                ))(os.path.join(os.path.expanduser("~"), f"inventory_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"))
            ),
            bg="#2196F3",
            fg="white",
            width=14,
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(button_bar, text="Close", command=print_win.destroy, width=10).pack(side=tk.LEFT, padx=5)

        if not rows:
            messagebox.showinfo("No Records", "There are no inventory records to print.", parent=inv_win)

    def save_all_inventory_as_pdf():
        """Export every inventory item to a standalone, paginated PDF report."""
        try:
            with sqlite3.connect("users.db") as connection:
                rows = connection.execute(
                    "SELECT item_id, barcode, item_name, supplier_name, quantity, price, purchase_price "
                    "FROM inventory ORDER BY item_name COLLATE NOCASE ASC, item_id ASC"
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Inventory PDF", f"Could not load inventory items:\n{error}", parent=inv_win
            )
            return

        if not rows:
            messagebox.showinfo("No Records", "There are no inventory items to export.", parent=inv_win)
            return

        output_path = filedialog.asksaveasfilename(
            parent=inv_win,
            title="Save All Inventory as PDF",
            defaultextension=".pdf",
            initialfile=f"inventory_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            filetypes=(("PDF files", "*.pdf"),),
        )
        if not output_path:
            return

        total_value = 0.0
        lines = [
            "INVENTORY REPORT - ALL ITEMS",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "ID | Barcode | Item | Supplier | Stock | Unit Price | Cost | Value",
            "-" * 100,
        ]
        for item_id, barcode, name, supplier, quantity, price, purchase_price in rows:
            qty = int(quantity or 0)
            unit_price = float(price or 0)
            cost = float(purchase_price or 0)
            value = qty * unit_price
            total_value += value
            lines.append(
                f"{item_id} | {barcode or 'N/A'} | {name or 'N/A'} | {supplier or 'N/A'} | "
                f"{qty} | PHP {unit_price:,.2f} | PHP {cost:,.2f} | PHP {value:,.2f}"
            )
        lines.extend(("", f"Total inventory items: {len(rows)}", f"Total inventory value: PHP {total_value:,.2f}"))

        # Build a simple PDF with built-in Helvetica so exporting does not
        # require an additional package. Wrap long item names across lines.
        wrapped_lines = []
        for line in lines:
            if not line:
                wrapped_lines.append("")
            else:
                wrapped_lines.extend(line[index:index + 125] for index in range(0, len(line), 125))
        page_lines = [wrapped_lines[index:index + 42] for index in range(0, len(wrapped_lines), 42)]

        def pdf_text(value):
            encoded = value.encode("cp1252", errors="replace")
            return b"(" + encoded.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"

        objects = [None]  # PDF object numbers are one-based.
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        objects.append(None)  # Pages tree, filled after page objects are created.
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        page_refs = []
        for page in page_lines:
            content = bytearray(b"BT /F1 8 Tf 36 559 Td 11 TL\n")
            for line in page:
                content.extend(pdf_text(line) + b" Tj T*\n")
            content.extend(b"ET")
            content_obj = len(objects) + 1
            objects.append(b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + bytes(content) + b"\nendstream")
            page_obj = len(objects) + 1
            objects.append(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj} 0 R >>".encode("ascii")
            )
            page_refs.append(f"{page_obj} 0 R")
        objects[2] = ("<< /Type /Pages /Kids [" + " ".join(page_refs) + f"] /Count {len(page_refs)} >>").encode("ascii")

        pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for number, obj in enumerate(objects[1:], start=1):
            offsets.append(len(pdf))
            pdf.extend(f"{number} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
        xref_offset = len(pdf)
        pdf.extend(f"xref\n0 {len(objects)}\n0000000000 65535 f \n".encode("ascii"))
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            f"trailer\n<< /Size {len(objects)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
        )
        try:
            with open(output_path, "wb") as pdf_file:
                pdf_file.write(pdf)
        except OSError as error:
            messagebox.showerror("Inventory PDF", f"Could not save the PDF:\n{error}", parent=inv_win)
            return
        messagebox.showinfo("PDF Saved", f"All {len(rows)} inventory item(s) were saved to:\n{output_path}", parent=inv_win)

    def receive_delivery():
        """Receive stock for an existing item and optionally update its prices/unit."""
        delivery_win = Toplevel(inv_win)
        delivery_win.title("Receive Delivery")
        delivery_win.geometry("900x560")
        delivery_win.minsize(720, 440)

        tk.Label(
            delivery_win,
            text="Receive Delivery — select an item, enter quantity received, and update item details.",
            font=("Arial", 11, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 6))

        item_search_frame = ttk.Frame(delivery_win)
        item_search_frame.pack(fill="x", padx=12, pady=(0, 4))
        ttk.Label(item_search_frame, text="Search item / barcode:").pack(side="left")
        delivery_search_var = tk.StringVar()
        delivery_search_entry = ttk.Entry(
            item_search_frame, textvariable=delivery_search_var, width=32
        )
        delivery_search_entry.pack(side="left", padx=6)
        scan_status = ttk.Label(item_search_frame, text="")
        scan_status.pack(side="left", padx=6)

        delivery_tree = ttk.Treeview(
            delivery_win,
            columns=("id", "name", "stock", "unit", "cost", "price"),
            show="headings",
            height=12,
        )
        for column, title, width, anchor in (
            ("id", "ID", 55, "center"),
            ("name", "Item", 260, "w"),
            ("stock", "Current Qty", 100, "e"),
            ("unit", "Unit", 90, "center"),
            ("cost", "Purchase Price", 130, "e"),
            ("price", "Unit Price", 120, "e"),
        ):
            delivery_tree.heading(column, text=title)
            delivery_tree.column(column, width=width, anchor=anchor)
        delivery_tree.pack(fill="both", expand=True, padx=12, pady=6)

        def refresh_delivery_items(select_id=None):
            delivery_tree.delete(*delivery_tree.get_children())
            with sqlite3.connect("users.db") as connection:
                rows = connection.execute(
                    "SELECT item_id, barcode, item_name, quantity, unit, purchase_price, price "
                    "FROM inventory ORDER BY item_name COLLATE NOCASE"
                ).fetchall()
            query = delivery_search_var.get().strip().casefold()
            for item_id, barcode, name, quantity, unit, cost, price in rows:
                if query and not any(
                    query in str(value or "").casefold()
                    for value in (item_id, barcode, name)
                ):
                    continue
                delivery_tree.insert("", tk.END, iid=str(item_id), values=(
                    item_id, name, quantity or 0, unit or "pcs",
                    f"{float(cost or 0):.2f}", f"{float(price or 0):.2f}",
                ))
            if select_id is not None and delivery_tree.exists(str(select_id)):
                delivery_tree.selection_set(str(select_id))
                delivery_tree.see(str(select_id))

        form = tk.LabelFrame(delivery_win, text="Delivery Details")
        form.pack(fill="x", padx=12, pady=6)
        received_var = tk.StringVar(value="0")
        cost_var = tk.StringVar()
        unit_var = tk.StringVar()
        price_var = tk.StringVar()
        fields = (
            ("Quantity Received", received_var),
            ("Purchase Price / Unit", cost_var),
            ("Unit", unit_var),
            ("Unit Selling Price", price_var),
        )
        for index, (label, variable) in enumerate(fields):
            tk.Label(form, text=label).grid(row=0, column=index, padx=6, pady=(6, 2), sticky="w")
            tk.Entry(form, textvariable=variable, width=19).grid(
                row=1, column=index, padx=6, pady=(0, 7), sticky="ew"
            )
            form.grid_columnconfigure(index, weight=1)

        def load_selected_delivery_item(_event=None):
            selected = delivery_tree.selection()
            if not selected:
                return
            values = delivery_tree.item(selected[0], "values")
            received_var.set("0")
            cost_var.set(str(values[4]))
            unit_var.set(str(values[3]))
            price_var.set(str(values[5]))

        delivery_tree.bind("<<TreeviewSelect>>", load_selected_delivery_item)

        def scan_delivery_item(event=None):
            """Use a keyboard-wedge scanner to find and select an inventory item."""
            scanned_code = delivery_search_entry.get().strip()
            if not scanned_code:
                return "break"
            delivery_search_var.set(scanned_code)
            refresh_delivery_items()
            try:
                with sqlite3.connect("users.db") as connection:
                    match = connection.execute(
                        "SELECT item_id FROM inventory WHERE barcode=? COLLATE NOCASE "
                        "OR CAST(item_id AS TEXT)=? LIMIT 1",
                        (scanned_code, scanned_code),
                    ).fetchone()
            except sqlite3.Error as exc:
                messagebox.showerror(
                    "Item Search", f"Could not look up the scanned barcode: {exc}",
                    parent=delivery_win,
                )
                return "break"
            if match and delivery_tree.exists(str(match[0])):
                delivery_tree.selection_set(str(match[0]))
                delivery_tree.focus(str(match[0]))
                delivery_tree.see(str(match[0]))
                load_selected_delivery_item()
                scan_status.configure(text="Item selected")
            else:
                scan_status.configure(text="No item matched that barcode")
            return "break"

        delivery_search_var.trace_add("write", lambda *_: refresh_delivery_items())
        delivery_search_entry.bind("<Return>", scan_delivery_item)
        delivery_search_entry.bind("<KP_Enter>", scan_delivery_item)
        ttk.Button(
            item_search_frame,
            text="Scan Item",
            command=lambda: (
                delivery_search_var.set(""),
                scan_status.configure(text="Scan a barcode; scanner should send Enter"),
                delivery_search_entry.focus_set(),
            ),
        ).pack(side="left", padx=4)

        def save_delivery():
            selected = delivery_tree.selection()
            if not selected:
                messagebox.showwarning("Select Item", "Select an inventory item first.", parent=delivery_win)
                return
            try:
                received = float(received_var.get().strip())
                purchase_price = float(cost_var.get().strip())
                unit_price = float(price_var.get().strip())
                unit = unit_var.get().strip()
                if received < 0 or purchase_price < 0 or unit_price < 0 or not unit:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Details",
                    "Enter a non-negative quantity and prices, and provide a unit.",
                    parent=delivery_win,
                )
                return

            item_id = int(selected[0])
            try:
                with sqlite3.connect("users.db") as connection:
                    connection.execute(
                        "UPDATE inventory SET quantity=COALESCE(quantity, 0) + ?, "
                        "purchase_price=?, unit=?, price=? WHERE item_id=?",
                        (received, purchase_price, unit, unit_price, item_id),
                    )
                fetch_inventory()
                refresh_delivery_items(item_id)
                messagebox.showinfo(
                    "Delivery Received",
                    f"Stock updated. {received:g} added to inventory.",
                    parent=delivery_win,
                )
            except sqlite3.Error as exc:
                messagebox.showerror("Database Error", str(exc), parent=delivery_win)

        refresh_delivery_items()
        actions = tk.Frame(delivery_win)
        actions.pack(fill="x", padx=12, pady=(2, 12))
        tk.Button(
            actions, text="Receive / Save", command=save_delivery,
            bg="#2e7d32", fg="white", width=16,
        ).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(
            actions, text="Refresh Items", command=refresh_delivery_items, width=14,
        ).pack(side=tk.LEFT)
        tk.Button(actions, text="Close", command=delivery_win.destroy, width=10).pack(side=tk.RIGHT)

    # Control Buttons
    btn_frame = tk.Frame(inv_win)
    btn_frame.pack(pady=10)

    tk.Button(btn_frame, text="📥 Receive Delivery", command=receive_delivery, bg="#2e7d32", fg="white", width=18).pack(side=tk.LEFT, padx=5)

    if current_user_role == "Admin":
        tk.Button(btn_frame, text="➕ Add Item", command=add_item_dialog, bg="#4CAF50", fg="white", width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="✏️ Edit Item", command=edit_item_dialog, bg="#ff9800", fg="white", width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="🗑️ Delete Item", command=delete_item, bg="#f44336", fg="white", width=12).pack(side=tk.LEFT, padx=5)

    tk.Button(btn_frame, text="🔄 Refresh", command=fetch_inventory, bg="#2196F3", fg="white", width=12).pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="🖨️ Print All Inventory", command=print_all_inventory_records, bg="#009688", fg="white", width=18).pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="💾 Save All as PDF", command=save_all_inventory_as_pdf, bg="#7B1FA2", fg="white", width=17).pack(side=tk.LEFT, padx=5)

    def send_selected_to_pos():
        """Open the POS window and preload the selected inventory item for quick checkout."""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select an item from the inventory list.")
            return

        vals = tree.item(selected[0])["values"]
        item_barcode = vals[1] if vals[1] != "N/A" else vals[0]
        pos_window = open_pos_window(
            parent=inv_win,
            current_user_role=current_user_role,
            current_user_name=(session.username if session and session.is_logged_in else None),
        )
        if hasattr(pos_window, "set_barcode"):
            pos_window.set_barcode(item_barcode)
        pos_window.focus_force()

    tk.Button(
        btn_frame,
        text="🛒 Send to POS",
        command=send_selected_to_pos,
        bg="#9C27B0",
        fg="white",
        width=12,
    ).pack(side=tk.LEFT, padx=5)

    fetch_inventory()
    


# ==========================================
# POS & PRICE LIST MODULE (WITH ADMIN VERIFICATION)
# ==========================================


def verify_admin_password_dialog(
    parent=None, current_user_name=None, current_user_role="Staff"
):
    """Prompts for Admin authorization password before sensitive operations.

    Strictly locks to current Admin username if an Admin is active.
    """
    if session and session.is_logged_in:
        current_user_name = session.username
        current_user_role = session.role

    result = {"authenticated": False}

    dialog = Toplevel(parent) if parent else Toplevel()
    dialog.title("Admin Authorization Required")
    dialog.resizable(False, False)

    if parent:
        dialog.transient(parent)
    dialog.grab_set()

    is_current_admin = (
        current_user_role == "Admin" and current_user_name is not None
    )

    if is_current_admin:
        dialog.geometry("340x180")
    else:
        dialog.geometry("340x220")

    tk.Label(
        dialog,
        text="🔒 Admin Authorization Required",
        font=("Arial", 11, "bold"),
        fg="#d32f2f",
    ).pack(pady=(12, 4))

    admin_user_entry = None

    if is_current_admin:
        tk.Label(
            dialog,
            text=f"Logged-in Admin: {current_user_name}",
            font=("Arial", 10, "bold"),
            fg="#1976D2",
        ).pack(pady=4)
    else:
        tk.Label(
            dialog, text="Admin Username:", font=("Arial", 9), fg="#555555"
        ).pack(pady=(2, 0))
        admin_user_entry = tk.Entry(dialog, width=26, font=("Arial", 10))
        admin_user_entry.pack(pady=3)

    tk.Label(
        dialog, text="Enter Admin Password:", font=("Arial", 9), fg="#555555"
    ).pack(pady=(4, 0))
    pwd_entry = tk.Entry(dialog, show="*", width=26, font=("Arial", 10))
    pwd_entry.pack(pady=4)

    if is_current_admin:
        pwd_entry.focus_set()
    else:
        admin_user_entry.focus_set()

    def check_password(event=None):
        target_username = (
            current_user_name
            if is_current_admin
            else admin_user_entry.get().strip()
        )
        input_pass = pwd_entry.get().strip()

        if not target_username:
            messagebox.showwarning(
                "Input Required",
                "Please enter an Admin username.",
                parent=dialog,
            )
            return

        if not input_pass:
            messagebox.showwarning(
                "Input Required", "Please enter the password.", parent=dialog
            )
            return

        hashed_input = hashlib.sha256(input_pass.encode("utf-8")).hexdigest()

        try:
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT password FROM users WHERE LOWER(username) = LOWER(?) AND role = 'Admin'",
                (target_username,),
            )
            row = cursor.fetchone()
            conn.close()

            if not row:
                messagebox.showerror(
                    "Access Denied",
                    f"No active Admin account found for '{target_username}'.",
                    parent=dialog,
                )
                return

            db_stored_password = row[0]

            if (
                input_pass == db_stored_password
                or hashed_input == db_stored_password
            ):
                result["authenticated"] = True
                dialog.destroy()
            else:
                messagebox.showerror(
                    "Access Denied",
                    f"Incorrect password for Admin '{target_username}'.",
                    parent=dialog,
                )
                pwd_entry.delete(0, tk.END)

        except sqlite3.Error as e:
            messagebox.showerror(
                "Database Error", f"Verification failed: {e}", parent=dialog
            )

    pwd_entry.bind("<Return>", check_password)
    if admin_user_entry:
        admin_user_entry.bind("<Return>", lambda e: pwd_entry.focus_set())

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=10)

    tk.Button(
        btn_frame,
        text="Confirm",
        command=check_password,
        bg="#4CAF50",
        fg="white",
        width=10,
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        btn_frame, text="Cancel", command=dialog.destroy, width=10
    ).pack(side=tk.LEFT, padx=5)

    if parent:
        parent.wait_window(dialog)
    else:
        dialog.wait_window()

    return result["authenticated"]


def open_pos_window(
    parent=None, current_user_role="Staff", current_user_name=None
):
    if session and session.is_logged_in:
        current_user_name = session.username
        current_user_role = session.role

    pos_win = Toplevel(parent) if parent else Toplevel()
    pos_win.title(
        f"Point of Sale (POS) & Price List - Logged in as: {current_user_role} ({current_user_name or 'Unknown'})"
    )
    pos_win.geometry("1240x760")
    pos_win.minsize(1120, 700)

    notebook = ttk.Notebook(pos_win)
    notebook.pack(fill="both", expand=True, padx=5, pady=5)

    pos_tab = ttk.Frame(notebook)
    price_tab = ttk.Frame(notebook)

    notebook.add(pos_tab, text="🛒 POS Checkout")
    notebook.add(price_tab, text="🏷️ Price List Catalog")

    # ------------------------------------------
    # TAB 1: POS CHECKOUT SYSTEM
    # ------------------------------------------
    cart = []

    # Two-column POS layout: actions and products on the left, cart and
    # checkout controls on the right.
    pos_split = tk.Frame(pos_tab)
    pos_split.pack(fill="both", expand=True, padx=8, pady=8)
    pos_split.grid_rowconfigure(0, weight=1)
    pos_split.grid_columnconfigure(0, weight=1, uniform="pos_panels")
    pos_split.grid_columnconfigure(1, weight=1, uniform="pos_panels")

    left_panel = tk.LabelFrame(
        pos_split, text="🛍️ Products & Actions", font=("Arial", 10, "bold")
    )
    left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

    right_panel = tk.LabelFrame(
        pos_split, text="🛒 Cart & Checkout", font=("Arial", 10, "bold")
    )
    # Keep Products & Actions and Cart & Checkout at equal 50/50 width.
    right_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

    top_frame = tk.Frame(left_panel)
    top_frame.pack(fill="x", padx=8, pady=8)

    tk.Label(
        top_frame,
        text="📷 Barcode / Item ID Scanner:",
        font=("Arial", 11, "bold"),
    ).pack(side=tk.LEFT, padx=5)
    barcode_entry = tk.Entry(top_frame, font=("Arial", 11), width=20)
    barcode_entry.pack(side=tk.LEFT, padx=5)
    barcode_entry.focus_set()

    pos_action_frame = tk.Frame(left_panel)
    pos_action_frame.pack(fill="x", padx=8, pady=(0, 8))

    def open_selection_dialog():
        sel_win = Toplevel(pos_win)
        sel_win.title("Select Item from Inventory")
        sel_win.geometry("325x210")

        tk.Label(sel_win, text="🔍 Search Item Name / Barcode:").pack(pady=5)
        s_var = tk.StringVar()
        s_entry = tk.Entry(sel_win, textvariable=s_var, width=35)
        s_entry.pack(pady=2)

        s_tree = ttk.Treeview(
            sel_win,
            columns=("ID", "Barcode", "Item Name", "Stock", "Price"),
            show="headings",
            height=10,
        )
        s_tree.heading("ID", text="ID")
        s_tree.heading("Barcode", text="Barcode")
        s_tree.heading("Item Name", text="Item Name")
        s_tree.heading("Stock", text="In Stock")
        s_tree.heading("Price", text="Price (₱)")

        s_tree.column("ID", width=40, anchor="center")
        s_tree.column("Barcode", width=100)
        s_tree.column("Item Name", width=220)
        s_tree.column("Stock", width=80, anchor="center")
        s_tree.column("Price", width=90, anchor="e")
        s_tree.pack(padx=10, pady=5, fill="both", expand=True)

        def populate_selection():
            for row in s_tree.get_children():
                s_tree.delete(row)
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            q = s_var.get().strip().lower()

            cursor.execute(
                "SELECT item_id, barcode, item_name, quantity, price FROM inventory"
            )
            for item in cursor.fetchall():
                if not q or any(q in str(col).lower() for col in item if col):
                    s_tree.insert(
                        "",
                        tk.END,
                        values=(
                            item[0],
                            item[1] or "N/A",
                            item[2],
                            item[3],
                            f"₱{item[4]:.2f}",
                        ),
                    )
            conn.close()

        s_var.trace_add("write", lambda *args: populate_selection())
        populate_selection()

        def confirm_selection():
            selected = s_tree.selection()
            if not selected:
                messagebox.showwarning(
                    "Selection Required", "Please select an item from the list.", parent=sel_win
                )
                return
            vals = s_tree.item(selected[0])["values"]
            item_id = vals[0]
            sel_win.destroy()
            add_item_by_id(item_id)

        add_selected_button = tk.Button(
            sel_win,
            text="➕ Add Selected to Cart",
            command=confirm_selection,
            bg="#2196F3",
            fg="white",
            state="disabled",
        )
        add_selected_button.pack(pady=10)

        def update_add_button(_event=None):
            add_selected_button.configure(
                state="normal" if s_tree.selection() else "disabled"
            )

        s_tree.bind("<<TreeviewSelect>>", update_add_button)
        s_tree.bind("<Double-1>", lambda _event: confirm_selection())
        sel_win.bind("<Escape>", lambda _event: sel_win.destroy())

    browse_inventory_button = tk.Button(
        pos_action_frame,
        text="🔍 Browse Inventory",
        command=open_selection_dialog,
        bg="#673AB7",
        fg="white",
    )
    browse_inventory_button.pack(side=tk.LEFT, padx=5)

    # Display all inventory items in the POS item menu.
    menu_frame = tk.LabelFrame(
        left_panel, text="🍽️ Item Menu", font=("Arial", 10, "bold")
    )
    menu_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    menu_canvas = tk.Canvas(menu_frame, highlightthickness=0)
    menu_scrollbar = ttk.Scrollbar(
        menu_frame, orient="vertical", command=menu_canvas.yview
    )
    menu_buttons = tk.Frame(menu_canvas)
    menu_window = menu_canvas.create_window((0, 0), window=menu_buttons, anchor="nw")
    menu_canvas.configure(yscrollcommand=menu_scrollbar.set)
    menu_canvas.pack(side=tk.LEFT, fill="both", expand=True)
    menu_scrollbar.pack(side=tk.RIGHT, fill="y")

    def resize_item_menu(event=None):
        """Arrange the menu buttons so all currently loaded items are visible."""
        children = menu_buttons.winfo_children()
        if not children:
            return

        # Wider cards give the product thumbnails room to display in full.
        columns = 3
        row_count = (len(children) + columns - 1) // columns

        # Remove weights from columns and rows that belonged to the old layout.
        for col in range(3):
            menu_buttons.grid_columnconfigure(
                col, weight=1 if col < columns else 0
            )
        for row in range(max(20, row_count)):
            menu_buttons.grid_rowconfigure(
                row, weight=1 if row < row_count else 0
            )

        for index, child in enumerate(children):
            row, col = divmod(index, columns)
            child.grid_configure(row=row, column=col, sticky="nsew")

        menu_canvas.itemconfigure(
            menu_window, width=max(1, menu_canvas.winfo_width())
        )
        menu_buttons.update_idletasks()
        menu_canvas.configure(scrollregion=menu_canvas.bbox("all"))

    menu_canvas.bind("<Configure>", resize_item_menu)
    menu_buttons.bind("<Configure>", lambda event: resize_item_menu())

    def scroll_item_menu(event):
        try:
            if not menu_canvas.winfo_exists():
                return
            menu_canvas.yview_scroll(
                -1 * (event.delta // 120 or (-1 if event.delta < 0 else 1)),
                "units",
            )
        except tk.TclError:
            # A global mouse-wheel binding may fire after this window is closed.
            return
        return "break"

    menu_canvas.bind_all("<MouseWheel>", scroll_item_menu, add="+")

    def refresh_item_menu():
        """Rebuild the item menu with every in-stock inventory item."""
        for widget in menu_buttons.winfo_children():
            widget.destroy()
        conn = sqlite3.connect("users.db")
        try:
            items = conn.execute(
                "SELECT item_id, item_name, price, quantity, "
                "product_photo, image_path, picture_path, product_picture "
                "FROM inventory "
                "WHERE quantity > 0 "
                "ORDER BY item_name COLLATE NOCASE ASC"
            ).fetchall()
        finally:
            conn.close()

        columns = 3
        for index, (item_id, name, price, stock, *image_paths) in enumerate(items):
            row, column = divmod(index, columns)
            item_card = tk.Frame(menu_buttons, bd=1, relief="solid", padx=4, pady=4)
            item_card.grid(row=row, column=column, padx=4, pady=4, sticky="nsew")

            thumbnail_area = tk.Frame(
                item_card, width=190, height=145, bg="#f3f4f6"
            )
            thumbnail_area.pack(fill="x", pady=(0, 4))
            thumbnail_area.pack_propagate(False)
            thumbnail = tk.Label(
                thumbnail_area,
                text="No image",
                bg="#f3f4f6",
                fg="#6b7280",
                anchor="center",
            )
            thumbnail.pack(fill="both", expand=True)

            image_path = next(
                (str(path).strip() for path in image_paths if path and str(path).strip()),
                "",
            )
            photo_loaded = False
            if image_path and os.path.isfile(image_path) and ImageTk is not None:
                try:
                    from PIL import Image as PILImage
                    with PILImage.open(image_path) as source_image:
                        # Fit the complete product image inside the thumbnail box
                        # without cropping its edges or changing its proportions.
                        # Fit the whole image within the preview area without cropping.
                        source_image.thumbnail((180, 135))
                        if source_image.mode not in ("RGB", "RGBA"):
                            source_image = source_image.convert("RGBA")
                        photo = ImageTk.PhotoImage(source_image)
                    thumbnail.configure(image=photo, text="")
                    thumbnail.image = photo
                    photo_loaded = True
                except Exception:
                    pass
            if not photo_loaded:
                try:
                    photo_loaded = load_product_photo_display(
                        item_id, thumbnail, img_size=(180, 135)
                    ) is not None
                except (sqlite3.Error, OSError, ValueError):
                    photo_loaded = False
            if not photo_loaded:
                thumbnail.configure(image="", text="No image")
                thumbnail.image = None

            tk.Label(
                item_card,
                text=f"{name}\n₱{float(price):,.2f}\nStock: {stock}",
                width=16,
                height=3,
                wraplength=130,
                bg="#4CAF50",
                fg="white",
                font=("Arial", 9, "bold"),
                justify="center",
            ).pack(fill="x")

            quantity_var = tk.StringVar(value="1")
            quantity_row = tk.Frame(item_card)
            quantity_row.pack(pady=(4, 2))

            def adjust_quantity(change, variable=quantity_var, max_stock=int(stock)):
                try:
                    current = int(variable.get())
                except ValueError:
                    current = 1
                variable.set(str(max(1, min(max_stock, current + change))))

            tk.Button(
                quantity_row, text="−", width=3,
                command=lambda variable=quantity_var, limit=int(stock): adjust_quantity(-1, variable, limit),
            ).pack(side=tk.LEFT)
            quantity_spinbox = tk.Spinbox(
                quantity_row, from_=1, to=max(1, int(stock)), textvariable=quantity_var,
                width=4, justify="center",
            )
            quantity_spinbox.pack(side=tk.LEFT, padx=4)
            quantity_spinbox.bind(
                "<Return>",
                lambda event, selected_id=item_id, variable=quantity_var: (
                    add_item_by_id(selected_id, quantity=variable.get()), "break"
                )[1],
            )
            tk.Button(
                quantity_row, text="+", width=3,
                command=lambda variable=quantity_var, limit=int(stock): adjust_quantity(1, variable, limit),
            ).pack(side=tk.LEFT)
            tk.Button(
                item_card,
                text="Add to Cart",
                command=lambda selected_id=item_id, variable=quantity_var: add_item_by_id(
                    selected_id, quantity=variable.get()
                ),
                bg="#2196F3",
                fg="white",
            ).pack(fill="x")
            menu_buttons.grid_rowconfigure(row, weight=1)
            menu_buttons.grid_columnconfigure(column, weight=1)

        menu_buttons.update_idletasks()
        menu_canvas.configure(scrollregion=menu_canvas.bbox("all"))
        menu_canvas.after_idle(resize_item_menu)

    def find_pos_inventory_item(title):
        """Find inventory records by barcode, item ID, or partial item name."""
        query = simpledialog.askstring(
            title,
            "Enter item name, barcode, or item ID:",
            initialvalue=barcode_entry.get().strip(),
            parent=pos_win,
        )
        if not query or not query.strip():
            return []
        query = query.strip()
        try:
            with sqlite3.connect("users.db") as conn:
                return conn.execute(
                    """SELECT item_name, barcode, quantity, price
                       FROM inventory
                       WHERE CAST(item_id AS TEXT) = ?
                          OR barcode = ? COLLATE NOCASE
                          OR item_name LIKE ? COLLATE NOCASE
                       ORDER BY item_name COLLATE NOCASE LIMIT 20""",
                    (query, query, f"%{query}%"),
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror(title, f"Could not search inventory:\n{error}", parent=pos_win)
            return []

    def price_inquiry():
        matches = find_pos_inventory_item("F1 - Price Inquiry")
        if not matches:
            messagebox.showinfo("Price Inquiry", "No matching inventory items found.", parent=pos_win)
            return
        details = "\n".join(
            f"{name} | Barcode: {barcode or 'N/A'} | Price: ₱{float(price or 0):,.2f}"
            for name, barcode, _stock, price in matches
        )
        messagebox.showinfo("Price Inquiry", details, parent=pos_win)

    def stock_availability():
        matches = find_pos_inventory_item("F2 - Stock Availability")
        if not matches:
            messagebox.showinfo("Stock Availability", "No matching inventory items found.", parent=pos_win)
            return
        details = "\n".join(
            f"{name} | Barcode: {barcode or 'N/A'} | Available: {stock}"
            for name, barcode, stock, _price in matches
        )
        messagebox.showinfo("Stock Availability", details, parent=pos_win)

    def apply_cart_discount():
        selected = cart_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Select Cart Item", "Select a cart item before applying a discount.", parent=pos_win
            )
            return
        item_index = cart_tree.index(selected[0])
        item = cart[item_index]
        percent = simpledialog.askfloat(
            "F3 - Discount",
            f"Discount percentage for {item['name']} (0-100):",
            minvalue=0,
            maxvalue=100,
            initialvalue=float(item.get("discount_percent", 0)),
            parent=pos_win,
        )
        if percent is None:
            return
        base_price = float(item.get("base_price", item["price"]))
        item["base_price"] = base_price
        item["discount_percent"] = percent
        item["price"] = round(base_price * (1 - percent / 100), 2)
        refresh_cart()

    def record_cash_collection():
        """Record a cash collection after administrator password verification."""
        if not verify_admin_password_dialog(
            parent=pos_win,
            current_user_name=current_user_name,
            current_user_role=current_user_role,
        ):
            return
        amount = simpledialog.askfloat(
            "F4 - Cash Collection",
            "Cash amount collected (₱):",
            minvalue=0.01,
            parent=pos_win,
        )
        if amount is None:
            return
        collector = simpledialog.askstring(
            "F4 - Cash Collection",
            "Collected by:",
            initialvalue=current_user_name or "",
            parent=pos_win,
        )
        if not collector or not collector.strip():
            return
        try:
            with sqlite3.connect("users.db") as conn:
                conn.execute(
                    """CREATE TABLE IF NOT EXISTS pos_cash_collections (
                        collection_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        collected_at TEXT NOT NULL,
                        amount REAL NOT NULL CHECK(amount > 0),
                        collected_by TEXT NOT NULL,
                        authorized_by TEXT NOT NULL
                    )"""
                )
                conn.execute(
                    "INSERT INTO pos_cash_collections "
                    "(collected_at, amount, collected_by, authorized_by) VALUES (?, ?, ?, ?)",
                    (
                        datetime.now().astimezone().isoformat(timespec="seconds"),
                        round(amount, 2),
                        collector.strip(),
                        current_user_name or "Admin",
                    ),
                )
        except sqlite3.Error as error:
            messagebox.showerror(
                "Cash Collection Error",
                f"Could not save the record:\n{error}",
                parent=pos_win,
            )
            return
        messagebox.showinfo(
            "Cash Collection Saved",
            f"₱{amount:,.2f} collected by {collector.strip()} recorded.",
            parent=pos_win,
        )

    def show_daily_sales_summary():
        """Show today's recorded sales total and transaction count."""
        try:
            initialize_sales_db()
            today = datetime.now().strftime("%Y-%m-%d")
            with sqlite3.connect("users.db") as conn:
                total, transactions = conn.execute(
                    "SELECT COALESCE(SUM(total_amount), 0), COUNT(*) FROM sales "
                    "WHERE date(COALESCE(timestamp, sale_date)) = ?",
                    (today,),
                ).fetchone()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Daily Sales Summary",
                f"Could not load today's sales:\n{error}",
                parent=pos_win,
            )
            return
        messagebox.showinfo(
            "F5 - Daily Sales Summary",
            f"Date: {today}\nTransactions: {transactions}\n"
            f"Total daily sales: ₱{total:,.2f}",
            parent=pos_win,
        )

    staff_time_button = None

    def record_staff_time():
        """Prompt for a registered staff member and toggle attendance."""
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        today = datetime.now().strftime("%Y-%m-%d")
        try:
            with sqlite3.connect("users.db") as conn:
                conn.execute(
                    """CREATE TABLE IF NOT EXISTS pos_staff_time_records (
                        record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        staff_name TEXT NOT NULL,
                        work_date TEXT NOT NULL,
                        time_in TEXT NOT NULL,
                        time_out TEXT
                    )"""
                )
                staff_rows = conn.execute(
                    "SELECT username FROM users "
                    "WHERE LOWER(COALESCE(role, '')) = 'staff' "
                    "ORDER BY username COLLATE NOCASE"
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Staff Time Error",
                f"Could not load registered staff:\n{error}",
                parent=pos_win,
            )
            return

        if not staff_rows:
            messagebox.showwarning(
                "F6 - Staff Time",
                "No registered staff accounts were found.",
                parent=pos_win,
            )
            return

        staff_window = Toplevel(pos_win)
        staff_window.title("F6 - Select Staff")
        staff_window.geometry("360x150")
        staff_window.transient(pos_win)
        staff_window.grab_set()

        tk.Label(staff_window, text="Select registered staff member:").pack(pady=(15, 5))
        staff_var = tk.StringVar(value=staff_rows[0][0])
        staff_combo = ttk.Combobox(
            staff_window,
            textvariable=staff_var,
            values=[row[0] for row in staff_rows],
            state="readonly",
            width=30,
        )
        staff_combo.pack()

        def save_staff_time():
            staff_name = staff_var.get().strip()
            if not staff_name:
                return
            if (
                str(current_user_role or "").strip().casefold() != "admin"
                and staff_name.casefold() != str(current_user_name or "").strip().casefold()
            ):
                if not verify_admin_password_dialog(
                    parent=staff_window,
                    current_user_name=current_user_name,
                    current_user_role=current_user_role,
                ):
                    return
            try:
                with sqlite3.connect("users.db") as conn:
                    active = conn.execute(
                        "SELECT record_id FROM pos_staff_time_records "
                        "WHERE staff_name = ? COLLATE NOCASE AND work_date = ? "
                        "AND time_out IS NULL ORDER BY record_id DESC LIMIT 1",
                        (staff_name, today),
                    ).fetchone()
                    if active:
                        conn.execute(
                            "UPDATE pos_staff_time_records SET time_out = ? WHERE record_id = ?",
                            (now, active[0]),
                        )
                        action = "Time out"
                    else:
                        conn.execute(
                            "INSERT INTO pos_staff_time_records "
                            "(staff_name, work_date, time_in) VALUES (?, ?, ?)",
                            (staff_name, today, now),
                        )
                        action = "Time in"
            except sqlite3.Error as error:
                messagebox.showerror(
                    "Staff Time Error",
                    f"Could not save the time record:\n{error}",
                    parent=staff_window,
                )
                return

            staff_window.destroy()
            if staff_time_button is not None:
                staff_time_button.configure(
                    bg="#dc2626" if action == "Time in" else "#16a34a"
                )
            messagebox.showinfo(
                "F6 - Staff Time",
                f"{action} recorded for {staff_name} at {now}.",
                parent=pos_win,
            )

        tk.Button(
            staff_window,
            text="Time In / Out",
            command=save_staff_time,
            bg="#16a34a",
            fg="white",
            width=18,
        ).pack(pady=12)
        staff_combo.focus_set()
        staff_window.bind("<Return>", lambda _event: save_staff_time())
        return

        # Existing attendance logic is retained below for compatibility with
        # older generated POS layouts.
        try:
            with sqlite3.connect("users.db") as conn:
                active = conn.execute(
                    "SELECT record_id FROM pos_staff_time_records "
                    "WHERE staff_name = ? COLLATE NOCASE AND work_date = ? "
                    "AND time_out IS NULL ORDER BY record_id DESC LIMIT 1",
                    (staff_name, today),
                ).fetchone()
                if active:
                    conn.execute(
                        "UPDATE pos_staff_time_records SET time_out = ? WHERE record_id = ?",
                        (now, active[0]),
                    )
                    action = "Time out"
                else:
                    conn.execute(
                        "INSERT INTO pos_staff_time_records "
                        "(staff_name, work_date, time_in) VALUES (?, ?, ?)",
                        (staff_name, today, now),
                    )
                    action = "Time in"
        except sqlite3.Error as error:
            messagebox.showerror(
                "Staff Time Error",
                f"Could not save the time record:\n{error}",
                parent=pos_win,
            )
            return
        if staff_time_button is not None:
            # After clocking in, show red for the next (time-out) action;
            # after clocking out, show green for the next (time-in) action.
            staff_time_button.configure(
                bg="#dc2626" if action == "Time in" else "#16a34a"
            )
        messagebox.showinfo(
            "F6 - Staff Time",
            f"{action} recorded for {staff_name} at {now}.",
            parent=pos_win,
        )

    def show_cash_collection_records():
        """Display recorded cash collections with collector and collection time."""
        try:
            with sqlite3.connect("users.db") as conn:
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pos_cash_collections'"
                ).fetchone()
                rows = conn.execute(
                    "SELECT collected_at, amount, collected_by, authorized_by "
                    "FROM pos_cash_collections ORDER BY collection_id DESC"
                ).fetchall() if exists else []
        except sqlite3.Error as error:
            messagebox.showerror(
                "Cash Collection Records",
                f"Could not load cash collection records:\n{error}",
                parent=pos_win,
            )
            return

        records_window = Toplevel(pos_win)
        records_window.title("F7 - Cash Collection Records")
        records_window.geometry("760x420")
        columns = ("Collected At", "Amount", "Collected By", "Authorized By")
        records_tree = ttk.Treeview(records_window, columns=columns, show="headings")
        for column, width in zip(columns, (220, 130, 180, 180)):
            records_tree.heading(column, text=column)
            records_tree.column(column, width=width, anchor="w")
        scrollbar = ttk.Scrollbar(records_window, orient="vertical", command=records_tree.yview)
        records_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill="y", padx=(0, 10), pady=10)
        records_tree.pack(side=tk.LEFT, fill="both", expand=True, padx=(10, 0), pady=10)

        for collected_at, amount, collected_by, authorized_by in rows:
            records_tree.insert(
                "", tk.END,
                values=(collected_at, f"₱{float(amount):,.2f}", collected_by, authorized_by),
            )
        if not rows:
            records_tree.insert("", tk.END, values=("No cash collection records", "", "", ""))

    def show_all_customer_records():
        """Open the previously built Customer Records module from POS F8."""
        open_records = getattr(root, "open_customer_record_window", None)
        if open_records is not None:
            open_records()
            return

        messagebox.showwarning(
            "All Customer Records",
            "The Customer Records module is not available.",
            parent=pos_win,
        )

    function_frame = tk.Frame(left_panel)
    function_frame.pack(fill="x", padx=8, pady=(0, 8))

    # Arrange POS function buttons as exactly 2 rows by 6 columns.
    for column in range(6):
        function_frame.grid_columnconfigure(column, weight=1, uniform="pos_function")

    function_buttons = (
        ("F1  Price Inquiry", price_inquiry, "#2563eb"),
        ("F2  Stock Availability", stock_availability, "#0f766e"),
        ("F3  Discount", apply_cart_discount, "#d97706"),
        ("F4  Cash Collection", record_cash_collection, "#7c3aed"),
        ("F5  Daily Sales", show_daily_sales_summary, "#0891b2"),
    )

    for column, (label, command, color) in enumerate(function_buttons):
        tk.Button(
            function_frame,
            text=label,
            command=command,
            bg=color,
            fg="white",
            font=("Arial", 9, "bold"),
        ).grid(row=0, column=column, sticky="ew", padx=2, pady=2)

    staff_time_button = tk.Button(
        function_frame,
        text="F6  Staff Time In/Out",
        command=record_staff_time,
        bg="#16a34a",
        fg="white",
        font=("Arial", 9, "bold"),
    )
    staff_time_button.grid(row=0, column=5, sticky="ew", padx=2, pady=2)

    tk.Button(
        function_frame,
        text="F7  cash_out rec",
        command=show_cash_collection_records,
        bg="#be123c",
        fg="white",
        font=("Arial", 9, "bold"),
    ).grid(row=1, column=0, sticky="ew", padx=2, pady=2)

    tk.Button(
        function_frame,
        text="F8  All Customer Rec",
        command=show_all_customer_records,
        bg="#4f46e5",
        fg="white",
        font=("Arial", 9, "bold"),
    ).grid(row=1, column=1, sticky="ew", padx=2, pady=2)

    def show_all_sales_report():
        """Open the complete sales report from the POS F9 shortcut."""
        try:
            initialize_sales_db()
            open_sales_report_window(
                parent=pos_win,
                current_user_role=current_user_role,
            )
        except (sqlite3.Error, OSError, tk.TclError) as error:
            messagebox.showerror(
                "Sales Report Error",
                f"Unable to open the all-sales report:\n{error}",
                parent=pos_win,
            )

    tk.Button(
        function_frame,
        text="F9  All Sales Report",
        command=show_all_sales_report,
        bg="#7c2d12",
        fg="white",
        font=("Arial", 9, "bold"),
    ).grid(row=1, column=2, sticky="ew", padx=2, pady=2)

    def dispatch_pos_function(event):
        if notebook.select() != str(pos_tab):
            return
        command = {
            "F1": price_inquiry,
            "F2": stock_availability,
            "F3": apply_cart_discount,
            "F4": record_cash_collection,
            "F5": show_daily_sales_summary,
            "F6": record_staff_time,
            "F7": show_cash_collection_records,
            "F8": show_all_customer_records,
            "F9": show_all_sales_report,
        }.get(event.keysym)
        if command is not None:
            command()
        return "break"

    for function_key in ("<F1>", "<F2>", "<F3>", "<F4>", "<F5>", "<F6>", "<F7>", "<F8>", "<F9>"):
        pos_win.bind(function_key, dispatch_pos_function)

    # Keep the transaction total, tendered amount, and change together at the
    # upper-right of the POS checkout panel for quick cashier reference.
    payment_frame = tk.LabelFrame(
        right_panel, text="Payment Summary", font=("Arial", 10, "bold")
    )
    payment_frame.pack(fill="x", padx=8, pady=(6, 2), anchor="ne")
    payment_frame.grid_columnconfigure(1, weight=1)

    tk.Label(payment_frame, text="Total Amount:", font=("Arial", 20, "bold")).grid(
        row=0, column=0, sticky="e", padx=(8, 4), pady=3
    )
    lbl_total = tk.Label(
        payment_frame, text="₱0.00", font=("Arial", 50, "bold"),
        fg="#740909", anchor="e"
    )
    lbl_total.grid(row=0, column=1, sticky="e", padx=8, pady=3)

    tk.Label(payment_frame, text="Payment Method:", font=("Arial", 11)).grid(
        row=1, column=0, sticky="e", padx=(8, 4), pady=3
    )
    payment_method_var = tk.StringVar(value="Cash")
    payment_method_combo = ttk.Combobox(
        payment_frame,
        textvariable=payment_method_var,
        values=("Cash", "Credit/Debit Card", "GCash", "Maya", "QR PH", "Bank Transfer", "Charge to Account"),
        state="readonly",
        width=16,
    )
    payment_method_combo.grid(row=1, column=1, sticky="e", padx=8, pady=3)

    tk.Label(payment_frame, text="Amount Tendered (₱):", font=("Arial", 11)).grid(
        row=2, column=0, sticky="e", padx=(8, 4), pady=3
    )
    paid_entry = tk.Entry(payment_frame, width=10, font=("Arial", 35, "bold"), justify="right")
    paid_entry.grid(row=2, column=1, sticky="e", padx=8, pady=3)

    change_label = tk.Label(
        payment_frame, text="Change: ₱0.00", font=("Arial", 35, "bold"),
        fg="#2E7D32", anchor="e"
    )
    change_label.grid(row=3, column=0, columnspan=2, sticky="e", padx=8, pady=(3, 6))

    prompt_table_number_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(
        payment_frame,
        text="Prompt for table number at checkout",
        variable=prompt_table_number_var,
    ).grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=(2, 6))

    cart_tree = ttk.Treeview(
        right_panel,
        columns=("Barcode", "Item Name", "Price", "Qty", "Subtotal"),
        show="headings",
    )
    cart_tree.heading("Barcode", text="Barcode")
    cart_tree.heading("Item Name", text="Item Name")
    cart_tree.heading("Price", text="Unit Price (₱)")
    cart_tree.heading("Qty", text="Quantity")
    cart_tree.heading("Subtotal", text="Subtotal (₱)")

    cart_tree.column("Barcode", width=120, anchor="center")
    cart_tree.column("Item Name", width=250)
    cart_tree.column("Price", width=100, anchor="e")
    cart_tree.column("Qty", width=80, anchor="center")
    cart_tree.column("Subtotal", width=120, anchor="e")
    cart_tree.pack(padx=8, pady=8, fill="both", expand=True)

    folder_frame = tk.Frame(right_panel)
    folder_frame.pack(fill="x", padx=8, pady=2)
    folder_frame.grid_columnconfigure(1, weight=1)

    tk.Label(folder_frame, text="📁 Save Receipts To:").grid(
        row=0, column=0, padx=5, sticky="w"
    )
    save_dir_var = tk.StringVar(
        value=os.path.join(os.path.expanduser("~"), "POS_Receipts")
    )
    save_dir_entry = tk.Entry(
        folder_frame, textvariable=save_dir_var, width=45
    )
    save_dir_entry.grid(row=0, column=1, padx=5, sticky="ew")
    

    def select_save_directory():
        chosen = filedialog.askdirectory(
            title="Select Folder to Auto-Save Receipts"
        )
        if chosen:
            save_dir_var.set(chosen)

    tk.Button(
        folder_frame, text="Browse...", command=select_save_directory
    ).grid(row=0, column=2, padx=2)
    
    def get_paid_amount(show_error=True):
        """Return the validated paid amount, or None if the cart is not fully paid."""
        subtotal = sum(item["price"] * item["qty"] for item in cart)
        total = round(subtotal + 1e-9, 2)
        paid_str = paid_entry.get().strip()

        if not paid_str:
            if show_error:
                messagebox.showerror(
                    "Payment Required",
                    "Please enter the amount paid before completing checkout.",
                    parent=pos_win,
                )
                paid_entry.focus_set()
            return None

        try:
            paid_value = float(paid_str)
            if paid_value != paid_value or paid_value in (float("inf"), float("-inf")):
                raise ValueError
            paid = round(paid_value, 2)
        except ValueError:
            if show_error:
                messagebox.showerror(
                    "Invalid Input",
                    "Please enter a valid numeric paid amount.",
                    parent=pos_win,
                )
                paid_entry.focus_set()
            return None

        if paid < total:
            if show_error:
                messagebox.showerror(
                    "Payment Error",
                    "Paid amount is less than the total amount.",
                    parent=pos_win,
                )
                paid_entry.focus_set()
            return None

        return paid

    def refresh_cart():
        for row in cart_tree.get_children():
            cart_tree.delete(row)

        total = 0.0
        for item in cart:
            price = float(item.get("price", 0) or 0)
            quantity = int(item.get("qty", 0) or 0)
            subtotal = price * quantity
            total += subtotal
            cart_tree.insert(
                "",
                tk.END,
                values=(
                    item.get("barcode", "N/A"),
                    item.get("name", ""),
                    f"₱{price:.2f}",
                    quantity,
                    f"₱{subtotal:.2f}",
                ),
            )
        total = round(total + 1e-9, 2)
        lbl_total.config(text=f"₱{total:.2f}")
        update_change_label()
        return total

    def update_change_label():
        try:
            subtotal = sum(item["price"] * item["qty"] for item in cart)
            total = round(subtotal + 1e-9, 2)
        except Exception:
            total = 0.0

        raw_value = paid_entry.get().strip()
        if not raw_value:
            change_label.config(text="Change: ₱0.00", fg="#666666")
            return

        try:
            paid = round(float(raw_value), 2)
        except ValueError:
            change_label.config(text="Change: ₱0.00", fg="#666666")
            return

        change = paid - total
        change_label.config(
            text=f"Change: ₱{change:.2f}",
            fg="#2E7D32" if change >= 0 else "#D32F2F",
        )

    paid_entry.bind("<KeyRelease>", lambda event: update_change_label())

    def add_item_by_id(identifier, quantity=None):
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT item_id, barcode, item_name, quantity, price, purchase_price "
            "FROM inventory WHERE barcode = ? OR item_id = ?",
            (str(identifier), str(identifier)),
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            messagebox.showerror(
                "Error",
                f"Item '{identifier}' not found in Inventory database.",
            )
            return

        # Support legacy inventory schemas that do not have purchase_price.
        if len(row) == 5:
            item_id, bcode, name, stock, price = row
            purchase_price = 0.0
        else:
            item_id, bcode, name, stock, price, purchase_price = row

        in_cart_qty = sum(i["qty"] for i in cart if i["item_id"] == item_id)
        available_stock = stock - in_cart_qty
        if available_stock <= 0:
            messagebox.showwarning(
                "Stock Alert",
                f"Cannot add item. Only {stock} units available in inventory stock.",
            )
            return

        if quantity is None:
            quantity = simpledialog.askinteger(
                "Item Quantity",
                f"Enter quantity for {name}:\nAvailable: {available_stock}",
                parent=pos_win,
                minvalue=1,
                maxvalue=available_stock,
            )
            if quantity is None:
                return
        else:
            try:
                quantity = int(quantity)
            except (TypeError, ValueError):
                messagebox.showwarning("Invalid Quantity", "Enter a whole-number quantity.", parent=pos_win)
                return
            if quantity < 1 or quantity > available_stock:
                messagebox.showwarning(
                    "Stock Alert",
                    f"Choose a quantity from 1 to {available_stock} for {name}.",
                    parent=pos_win,
                )
                return

        for item in cart:
            if item["item_id"] == item_id:
                item["qty"] += quantity
                refresh_cart()
                return

        cart.append(
            {
                "item_id": item_id,
                "barcode": bcode or "N/A",
                "name": name,
                "price": price,
                "base_price": price,
                "discount_percent": 0.0,
                "purchase_price": purchase_price or 0.0,
                "qty": quantity,
            }
        )
        refresh_cart()

    def add_barcode_item(event=None):
        code = barcode_entry.get().strip()
        barcode_entry.delete(0, tk.END)
        if code:
            add_item_by_id(code)

    barcode_entry.bind("<Return>", add_barcode_item)
    scanner_state = {"connection": None, "buffer": ""}

    def scan_with_barcode_device():
        """Listen for one barcode from a connected serial scanner."""
        if scanner_state["connection"] is not None:
            try:
                scanner_state["connection"].close()
            except Exception:
                pass
            scanner_state.update(connection=None, buffer="")
            scan_device_button.configure(text="📷 Scan Barcode")
            return

        try:
            import serial
            from serial.tools import list_ports

            ports = list(list_ports.comports())
        except ImportError:
            messagebox.showinfo(
                "Barcode Scanner",
                "Connect a USB keyboard/HID scanner and scan into the barcode field, or install pyserial to use a serial scanner.",
                parent=pos_win,
            )
            barcode_entry.focus_set()
            return
        except Exception as exc:
            messagebox.showerror(
                "Barcode Scanner", f"Could not search for scanners: {exc}", parent=pos_win
            )
            return

        if not ports:
            messagebox.showinfo(
                "Barcode Scanner",
                "No serial scanner detected. A USB keyboard/HID scanner can scan directly into the barcode field.",
                parent=pos_win,
            )
            barcode_entry.focus_set()
            return

        if len(ports) == 1:
            selected_port = ports[0].device
        else:
            labels = [f"{port.device} — {port.description}" for port in ports]
            selected = simpledialog.askstring(
                "Select Barcode Scanner",
                "Available devices:\n" + "\n".join(labels) + "\n\nEnter the port name:",
                initialvalue=ports[0].device,
                parent=pos_win,
            )
            if not selected:
                return
            selected_port = selected.strip()
            if selected_port not in {port.device for port in ports}:
                messagebox.showerror(
                    "Barcode Scanner", "Select a port from the detected devices.", parent=pos_win
                )
                return

        try:
            scanner_state["connection"] = serial.Serial(
                selected_port, baudrate=9600, timeout=0
            )
        except Exception as exc:
            messagebox.showerror(
                "Barcode Scanner", f"Could not connect to {selected_port}: {exc}", parent=pos_win
            )
            return

        scanner_state["buffer"] = ""
        scan_device_button.configure(text="Stop Scanning")
        barcode_entry.focus_set()

        def read_scanner():
            connection = scanner_state["connection"]
            if connection is None:
                return
            try:
                if connection.in_waiting:
                    scanner_state["buffer"] += connection.read(
                        connection.in_waiting
                    ).decode("utf-8", errors="ignore")
                buffer = scanner_state["buffer"]
                if "\\n" in buffer or "\\r" in buffer:
                    code = buffer.strip()
                    connection.close()
                    scanner_state.update(connection=None, buffer="")
                    scan_device_button.configure(text="📷 Scan Barcode")
                    if code:
                        barcode_entry.delete(0, tk.END)
                        barcode_entry.insert(0, code)
                        add_barcode_item()
                    return
            except Exception as exc:
                try:
                    connection.close()
                except Exception:
                    pass
                scanner_state.update(connection=None, buffer="")
                scan_device_button.configure(text="📷 Scan Barcode")
                messagebox.showerror(
                    "Barcode Scanner", f"Could not read barcode: {exc}", parent=pos_win
                )
                return
            pos_win.after(50, read_scanner)

        read_scanner()

    scan_device_button = tk.Button(
        pos_action_frame,
        text="📷 Scan Barcode",
        command=scan_with_barcode_device,
        bg="#00897B",
        fg="white",
    )
    scan_device_button.pack(side=tk.LEFT, padx=5)

    tk.Button(
        pos_action_frame,
        text="➕ Add to Cart",
        command=add_barcode_item,
        bg="#2196F3",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        pos_action_frame,
        text="📦 Manage Inventory",
        command=lambda: open_inventory_window(
            pos_win, current_user_role=current_user_role
        ),
        bg="#009688",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    def manage_barcode_scanners():
        """Search for serial barcode scanners and manage saved device entries."""
        scanner_win = Toplevel(pos_win)
        scanner_win.title("Barcode Scanner Devices")
        scanner_win.geometry("620x390")
        scanner_win.transient(pos_win)

        try:
            with sqlite3.connect("users.db") as connection:
                connection.execute(
                    """CREATE TABLE IF NOT EXISTS pos_barcode_scanners (
                        port TEXT PRIMARY KEY,
                        description TEXT NOT NULL DEFAULT '',
                        added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )"""
                )
        except sqlite3.Error as exc:
            messagebox.showerror("Scanner Error", f"Could not open scanner settings: {exc}", parent=scanner_win)
            scanner_win.destroy()
            return

        ttk.Label(
            scanner_win,
            text="Connect a serial barcode scanner, then choose Search Devices. USB keyboard/HID scanners work by scanning into the POS barcode field.",
            wraplength=590,
        ).pack(anchor="w", padx=12, pady=(12, 8))

        scanner_tree = ttk.Treeview(scanner_win, columns=("Port", "Device", "Status"), show="headings", height=11)
        for column, width in (("Port", 100), ("Device", 360), ("Status", 130)):
            scanner_tree.heading(column, text=column)
            scanner_tree.column(column, width=width, anchor="w")
        scanner_tree.pack(fill="both", expand=True, padx=12, pady=4)
        detected = {}

        def search_devices():
            scanner_tree.delete(*scanner_tree.get_children())
            detected.clear()
            try:
                from serial.tools import list_ports
                for device in list_ports.comports():
                    detected[str(device.device)] = str(device.description or "Serial device")
            except ImportError:
                messagebox.showinfo(
                    "Scanner Search",
                    "Serial scanner search requires pyserial (pip install pyserial). USB keyboard/HID scanners can scan directly into the POS barcode field.",
                    parent=scanner_win,
                )
            except Exception as exc:
                messagebox.showerror("Scanner Search", f"Could not search devices: {exc}", parent=scanner_win)

            try:
                with sqlite3.connect("users.db") as connection:
                    saved = dict(connection.execute("SELECT port, description FROM pos_barcode_scanners"))
            except sqlite3.Error as exc:
                messagebox.showerror("Scanner Error", f"Could not load saved scanners: {exc}", parent=scanner_win)
                return

            for port in sorted(set(detected) | set(saved)):
                status = "Connected" if port in detected else "Saved / offline"
                scanner_tree.insert("", tk.END, values=(port, detected.get(port) or saved[port], status))
            if not detected and not saved:
                scanner_tree.insert("", tk.END, values=("", "No serial devices found", ""))

        def add_scanner():
            selected = scanner_tree.selection()
            if not selected:
                messagebox.showwarning("Select Device", "Select a detected scanner first.", parent=scanner_win)
                return
            port = str(scanner_tree.item(selected[0], "values")[0]).strip()
            description = detected.get(port)
            if not port or not description:
                messagebox.showwarning("Unavailable Device", "Only a currently detected device can be added.", parent=scanner_win)
                return
            try:
                with sqlite3.connect("users.db") as connection:
                    connection.execute(
                        "INSERT OR REPLACE INTO pos_barcode_scanners (port, description) VALUES (?, ?)",
                        (port, description),
                    )
                search_devices()
            except sqlite3.Error as exc:
                messagebox.showerror("Scanner Error", f"Could not save scanner: {exc}", parent=scanner_win)

        def delete_scanner():
            selected = scanner_tree.selection()
            if not selected:
                messagebox.showwarning("Select Device", "Select a saved scanner to delete.", parent=scanner_win)
                return
            port = str(scanner_tree.item(selected[0], "values")[0]).strip()
            try:
                with sqlite3.connect("users.db") as connection:
                    cursor = connection.execute("DELETE FROM pos_barcode_scanners WHERE port = ?", (port,))
                if cursor.rowcount == 0:
                    messagebox.showinfo("Not Saved", "This device is not in the saved scanner list.", parent=scanner_win)
                search_devices()
            except sqlite3.Error as exc:
                messagebox.showerror("Scanner Error", f"Could not delete scanner: {exc}", parent=scanner_win)

        scanner_actions = tk.Frame(scanner_win)
        scanner_actions.pack(fill="x", padx=12, pady=10)
        ttk.Button(scanner_actions, text="Search Devices", command=search_devices).pack(side=tk.LEFT, padx=4)
        ttk.Button(scanner_actions, text="Add Scanner", command=add_scanner).pack(side=tk.LEFT, padx=4)
        ttk.Button(scanner_actions, text="Delete Scanner", command=delete_scanner).pack(side=tk.LEFT, padx=4)
        ttk.Button(scanner_actions, text="Close", command=scanner_win.destroy).pack(side=tk.RIGHT, padx=4)
        search_devices()

    tk.Button(
        pos_action_frame,
        text="🔎 Manage Scanners",
        command=manage_barcode_scanners,
        bg="#607D8B",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    refresh_item_menu()

    def delete_cart_item():
        selected = cart_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Selection Required",
                "Please select an item from the cart to delete.",
            )
            return

        if verify_admin_password_dialog(
            parent=pos_win,
            current_user_name=current_user_name,
            current_user_role=current_user_role,
        ):
            item_idx = cart_tree.index(selected[0])
            deleted_item = cart.pop(item_idx)
            refresh_cart()
            messagebox.showinfo(
                "Success", f"Removed '{deleted_item['name']}' from cart."
            )

    def process_checkout():
        if not cart:
            messagebox.showwarning("Empty Cart", "Cart is empty!")
            return

        subtotal = sum(i["price"] * i["qty"] for i in cart)
        total = round(subtotal + 1e-9, 2)
        payment_method = payment_method_var.get().strip()
        charged_customer = ""
        charged_contact = ""

        if payment_method == "Charge to Account":
            charged_customer_id = (simpledialog.askstring(
                "Charge to Account",
                "Enter Customer ID:",
                parent=pos_win,
            ) or "").strip()
            if not charged_customer_id:
                messagebox.showwarning(
                    "Customer ID Required",
                    "Enter a Customer ID before charging to an account.",
                    parent=pos_win,
                )
                return

            try:
                with sqlite3.connect("accounts_receivable.db") as profile_conn:
                    profile = profile_conn.execute("""
                        SELECT name, contact_number, customer_id, valid_id_number
                        FROM customer_profiles
                        WHERE customer_id=?
                    """, (charged_customer_id,)).fetchone()
            except sqlite3.Error as exc:
                messagebox.showerror(
                    "Customer Record Error",
                    f"Could not load the customer record:\n{exc}",
                    parent=pos_win,
                )
                return

            if profile is None:
                if messagebox.askyesno(
                    "Customer Not Found",
                    f"Customer ID '{charged_customer_id}' was not found. Add a new customer record now?",
                    parent=pos_win,
                ):
                    open_customer_record_window(
                        customer_id=charged_customer_id, profile_only=True
                    )
                return

            recorded_customer_id = str(profile[2] or "").strip()
            if not recorded_customer_id or charged_customer_id != recorded_customer_id:
                messagebox.showerror(
                    "Customer ID Mismatch",
                    "The entered Customer ID does not exactly match the ID saved in Customer Records. Checkout cannot proceed.",
                    parent=pos_win,
                )
                return

            recorded_name = str(profile[0] or "").strip()
            charged_contact = str(profile[1] or "").strip()

            # Charge checkout uses the saved Customer Record.  Do not prompt for
            # the customer's name or mobile number during checkout.
            charged_customer = recorded_name or charged_customer_id
            paid = 0.0
            paid_entry.delete(0, tk.END)
            paid_entry.insert(0, "0.00")
        else:
            paid = get_paid_amount(show_error=True)
            if paid is None:
                return

        table_number = None
        if prompt_table_number_var.get():
            table_number = simpledialog.askstring(
                "Table Number",
                "Enter the table number for this customer:",
                parent=pos_win,
            )
            if table_number is None:
                return
            table_number = table_number.strip()
            if not table_number:
                messagebox.showwarning(
                    "Table Number Required",
                    "Enter a table number or turn off the table-number prompt.",
                    parent=pos_win,
                )
                return

        # The table number is stored for receipts and queue display.  It does
        # not require or trigger a physical buzzer.
        """
        messagebox.showinfo(
            "Customer Buzzer Assigned",
            f"Customer buzzer number {buzzer_number} has been assigned.\nThe buzzer will ring only when triggered from the queue display.",
            parent=pos_win,
        )"""

        change = paid - total

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        try:
            for item in cart:
                cursor.execute(
                    "UPDATE inventory SET quantity = quantity - ? WHERE item_id = ?",
                    (item["qty"], item["item_id"]),
                )
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror("Database Error", f"Checkout failed: {e}")
            return
        finally:
            conn.close()

        # Save the completed checkout for the Sales Reports module.
        try:
            sale_id = record_sale_transaction(
                cart,
                total,
                paid,
                change,
                cashier_name=current_user_name or "System",
                table_number=table_number,
            )
        except sqlite3.Error as e:
            messagebox.showerror(
                "Sales Recording Error",
                f"Inventory was updated, but the sale could not be recorded:\n{e}",
                parent=pos_win,
            )
            return

        # Record account charges in every customer/A/R module.  Charge to
        # Account checkouts share the sale ID as the authoritative charge ID.
        if payment_method == "Charge to Account":
            try:
                charge_items = "; ".join(
                    f"{item['name']} x{item['qty']}" for item in cart
                ) or "Charge on Account"
                charged_transaction_date = datetime.now().strftime("%Y-%m-%d")

                record_pos_customer_transaction(
                    {
                        "charge_id": str(sale_id),
                        "customer_id": charged_customer_id,
                        "customer_name": charged_customer,
                        "contact_number": charged_contact,
                        "charge_amount": str(total),
                        "payment_amount": 0,
                        "item_credited": charge_items,
                        "transaction_date": charged_transaction_date,
                    },
                    database="users.db",
                )

                with sqlite3.connect("users.db") as account_conn:
                    account_conn.execute(
                        """CREATE TABLE IF NOT EXISTS pos_charge_accounts (
                            contact TEXT PRIMARY KEY,
                            customer_name TEXT NOT NULL,
                            balance REAL NOT NULL DEFAULT 0,
                            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                        )"""
                    )
                    account_conn.execute(
                        """CREATE TABLE IF NOT EXISTS pos_account_charges (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            sale_id TEXT NOT NULL UNIQUE,
                            contact TEXT NOT NULL,
                            customer_name TEXT NOT NULL,
                            amount REAL NOT NULL,
                            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                        )"""
                    )
                    account_conn.execute(
                        """CREATE TABLE IF NOT EXISTS pos_customers (
                            contact TEXT PRIMARY KEY,
                            customer_name TEXT NOT NULL,
                            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            last_sale_id TEXT
                        )"""
                    )
                    account_conn.execute(
                        """CREATE TABLE IF NOT EXISTS account_receivables (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            customer_name TEXT NOT NULL,
                            customer_contact TEXT NOT NULL DEFAULT '',
                            reference_no TEXT NOT NULL DEFAULT '',
                            credited_item TEXT NOT NULL,
                            original_amount REAL NOT NULL CHECK(original_amount >= 0),
                            amount_paid REAL NOT NULL DEFAULT 0,
                            balance REAL NOT NULL DEFAULT 0,
                            status TEXT NOT NULL DEFAULT 'Pending',
                            credited_date TEXT NOT NULL,
                            due_date TEXT NOT NULL DEFAULT '',
                            notes TEXT NOT NULL DEFAULT '',
                            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                        )"""
                    )
                    account_conn.execute(
                        """INSERT INTO pos_customers
                           (contact, customer_name, last_sale_id)
                           VALUES (?, ?, ?)
                           ON CONFLICT(contact) DO UPDATE SET
                               customer_name = excluded.customer_name,
                               updated_at = CURRENT_TIMESTAMP,
                               last_sale_id = excluded.last_sale_id""",
                        (charged_contact, charged_customer, str(sale_id)),
                    )
                    charge_cursor = account_conn.execute(
                        """INSERT OR IGNORE INTO pos_account_charges
                           (sale_id, contact, customer_name, amount)
                           VALUES (?, ?, ?, ?)""",
                        (str(sale_id), charged_contact, charged_customer, total),
                    )
                    if charge_cursor.rowcount:
                        account_conn.execute(
                            """INSERT INTO pos_charge_accounts
                               (contact, customer_name, balance)
                               VALUES (?, ?, ?)
                               ON CONFLICT(contact) DO UPDATE SET
                                   customer_name = excluded.customer_name,
                                   balance = pos_charge_accounts.balance + excluded.balance,
                                   updated_at = CURRENT_TIMESTAMP""",
                            (charged_contact, charged_customer, total),
                        )

                    existing_ar = account_conn.execute(
                        "SELECT id FROM account_receivables WHERE reference_no=?",
                        (str(sale_id),),
                    ).fetchone()
                    ar_values = (
                        charged_customer, charged_contact, str(sale_id), charge_items,
                        float(total), float(total), "Pending", charged_transaction_date,
                    )
                    if existing_ar:
                        account_conn.execute(
                            """UPDATE account_receivables SET customer_name=?, customer_contact=?,
                               reference_no=?, credited_item=?, original_amount=original_amount + ?,
                               balance=balance + ?, status='Pending', credited_date=?,
                               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                            (charged_customer, charged_contact, str(sale_id), charge_items,
                             float(total), float(total), charged_transaction_date, existing_ar[0]),
                        )
                    else:
                        account_conn.execute(
                            """INSERT INTO account_receivables
                               (customer_name, customer_contact, reference_no, credited_item,
                                original_amount, amount_paid, balance, status, credited_date)
                               VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)""",
                            ar_values,
                        )
                    account_conn.commit()
            except (sqlite3.Error, ValueError) as e:
                messagebox.showerror(
                    "Account Recording Error",
                    f"The sale was recorded, but Accounts Receivable and Customer Records were not synchronized:\n{e}",
                    parent=pos_win,
                )
                return

        # Generate Receipt String with Philippine Peso symbol (₱)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        store_header = build_store_receipt_header()
        r_text = f"{store_header}\n"
        r_text += f"Transaction #: {sale_id}\n"
        r_text += f"Date: {timestamp}\n"
        r_text += f"Staff Name: {current_user_name or 'System'}\n"
        r_text += f"Payment Method: {payment_method_var.get()}\n"
        if payment_method == "Charge to Account":
            r_text += f"Account Customer: {charged_customer}\n"
            r_text += f"Customer Contact: {charged_contact}\n"
        if table_number:
            r_text += f"Table Number: {table_number}\n"
        r_text += f"{'-' * 42}\n"
        for item in cart:
            r_text += f"{item['name'][:22]:<22} x{item['qty']}  ₱{item['price'] * item['qty']:.2f}\n"
        r_text += f"{'-' * 42}\n"
        r_text += f"Subtotal:                    ₱{subtotal:.2f}\n"
        r_text += f"TOTAL:                       ₱{total:.2f}\n"
        r_text += f"Paid:                        ₱{paid:.2f}\n"
        r_text += f"Change:                      ₱{change:.2f}\n"
        r_text += f"{'=' * 42}\n"
        r_text += f"{'Thank you for your purchase!':^42}\n"

        # Save receipt text and PDF files to the configured target directory.
        out_folder = save_dir_var.get().strip()
        try:
            if not out_folder:
                raise OSError("Select a folder for saving receipts.")
            os.makedirs(out_folder, exist_ok=True)
            file_name = (
                f"Receipt_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            )
            saved_file_path = os.path.join(out_folder, file_name)
            with open(saved_file_path, "w", encoding="utf-8") as f:
                f.write(r_text)
            pdf_path = os.path.splitext(saved_file_path)[0] + ".pdf"

            # Generate a basic text PDF without requiring an optional package.
            pdf_lines = r_text.replace("₱", "PHP ").splitlines()
            pages = [pdf_lines[i:i + 55] for i in range(0, len(pdf_lines), 55)] or [[]]
            objects = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"]
            page_ids = []
            for page_lines in pages:
                page_id = len(objects) + 1
                content_id = page_id + 1
                page_ids.append(page_id)
                commands = ["BT"]
                for line_number, line in enumerate(page_lines):
                    safe_line = line.encode("ascii", errors="replace").decode("ascii")
                    safe_line = safe_line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                    commands.append(
                        f"/F1 10 Tf 1 0 0 1 40 {750 - line_number * 13} Tm ({safe_line}) Tj"
                    )
                commands.append("ET")
                stream = "\n".join(commands).encode("ascii")
                objects.append(
                    f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                    f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode("ascii")
                )
                objects.append(
                    f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
                    + stream + b"\nendstream"
                )

            objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
            kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
            objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
            pdf_data = bytearray(b"%PDF-1.4\n")
            offsets = [0]
            for object_id, body in enumerate(objects, start=1):
                offsets.append(len(pdf_data))
                pdf_data.extend(f"{object_id} 0 obj\n".encode("ascii"))
                pdf_data.extend(body + b"\nendobj\n")
            xref_offset = len(pdf_data)
            pdf_data.extend(
                f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")
            )
            for offset in offsets[1:]:
                pdf_data.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
            pdf_data.extend(
                f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
            )
            with open(pdf_path, "wb") as pdf_file:
                pdf_file.write(pdf_data)
        except Exception as file_err:
            messagebox.showwarning(
                "Save Warning", f"Could not save receipt text/PDF: {file_err}", parent=pos_win
            )

        # Receipt Preview & Printing Dialog
        receipt_win = Toplevel(pos_win)
        receipt_win.title("Receipt Preview & Actions")
        receipt_win.geometry("420x560")

        txt = scrolledtext.ScrolledText(
            receipt_win, width=50, height=20, font=("Courier", 10)
        )
        txt.pack(padx=10, pady=10)
        txt.insert(tk.END, r_text)
        txt.config(state="disabled")

        r_btn_frame = tk.Frame(receipt_win)
        r_btn_frame.pack(pady=5)

        def print_preview_receipt(event=None):
            print_receipt_text(r_text, receipt_win)
            return "break"

        # Print Button with ₱ Symbol support.  Enter/KP_Enter activates the
        # same action and the Print Receipt button is the dialog default.
        print_receipt_button = tk.Button(
            r_btn_frame,
            text="🖨️ Print Receipt",
            command=print_preview_receipt,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold"),
            width=14,
        )
        print_receipt_button.pack(side=tk.LEFT, padx=5)

        # Handle both the main Enter key and Windows numeric-keypad Enter
        # while focus is anywhere in the receipt dialog.
        receipt_win.bind("<Return>", print_preview_receipt)
        receipt_win.bind("<KP_Enter>", print_preview_receipt)
        print_receipt_button.configure(default="active")
        print_receipt_button.focus_set()

        close_receipt_button = tk.Button(
            r_btn_frame,
            text="✖ Close",
            command=receipt_win.destroy,
            width=10,
        )
        close_receipt_button.pack(side=tk.LEFT, padx=5)

        # Let the selected button handle Enter, including the numeric keypad Enter.
        close_receipt_button.bind("<Return>", lambda _event: (receipt_win.destroy(), "break")[1])
        close_receipt_button.bind("<KP_Enter>", lambda _event: (receipt_win.destroy(), "break")[1])

        receipt_win.bind("<Right>", lambda _event: (close_receipt_button.focus_set(), "break")[1])
        receipt_win.bind("<Left>", lambda _event: (print_receipt_button.focus_set(), "break")[1])

        cart.clear()
        paid_entry.delete(0, tk.END)
        refresh_cart()
        refresh_item_menu()
        fetch_price_list()

    # Pressing Enter after entering the paid amount completes the checkout.
    paid_entry.bind("<Return>", lambda event: process_checkout())

    # Keep cart actions in a separate row below the receipt destination controls.
    checkout_button = tk.Button(
        folder_frame,
        text="💳 Checkout",
        command=process_checkout,
        bg="#4CAF50",
        fg="white",
        font=("Arial", 10, "bold"),
        width=12,
        takefocus=True,
    )
    checkout_button.grid(row=1, column=2, padx=5, pady=(4, 2), sticky="e")

    def activate_checkout_with_enter(event=None):
        process_checkout()
        return "break"

    # When the Checkout button is focused/selected, Enter or numeric-keypad
    # Enter activates checkout exactly once.
    checkout_button.bind("<Return>", activate_checkout_with_enter)
    checkout_button.bind("<KP_Enter>", activate_checkout_with_enter)

    tk.Button(
        folder_frame,
        text="🗑️ Delete Item",
        command=delete_cart_item,
        bg="#f44336",
        fg="white",
        width=12,
    ).grid(row=1, column=1, padx=5, pady=(4, 2), sticky="e")

    # ------------------------------------------
    # TAB 2: PRICE LIST & CATALOG
    # ------------------------------------------
    p_search_frame = tk.Frame(price_tab)
    p_search_frame.pack(fill="x", padx=10, pady=10)

    tk.Label(p_search_frame, text="🔍 Search Item/Barcode:").pack(
        side=tk.LEFT, padx=5
    )
    p_search_var = tk.StringVar()
    p_search_entry = tk.Entry(
        p_search_frame, textvariable=p_search_var, width=30
    )
    p_search_entry.pack(side=tk.LEFT, padx=5)

    def start_barcode_scan():
        """Focus the search field for a keyboard-wedge barcode scanner."""
        p_search_var.set("")
        p_search_entry.focus_set()

    def select_scanned_barcode(event=None):
        """Select the matching catalog row when the scanner sends Enter."""
        scanned_code = p_search_var.get().strip().casefold()
        if scanned_code:
            for row_id in price_tree.get_children():
                values = price_tree.item(row_id, "values")
                if len(values) > 1 and str(values[1]).strip().casefold() == scanned_code:
                    price_tree.selection_set(row_id)
                    price_tree.focus(row_id)
                    price_tree.see(row_id)
                    break
        return "break"

    p_search_entry.bind("<Return>", select_scanned_barcode)
    tk.Button(
        p_search_frame,
        text="▦ Scan Barcode",
        command=start_barcode_scan,
        bg="#4CAF50",
        fg="white",
    ).pack(side=tk.LEFT, padx=5)

    price_tree = ttk.Treeview(
        price_tab,
        columns=("ID", "Barcode", "Item Name", "Supplier", "Stock", "Price"),
        show="headings",
        height=12,
    )
    price_tree.heading("ID", text="ID")
    price_tree.heading("Barcode", text="Barcode")
    price_tree.heading("Item Name", text="Item Name")
    price_tree.heading("Supplier", text="Supplier")
    price_tree.heading("Stock", text="In Stock")
    price_tree.heading("Price", text="Unit Price (₱)")

    price_tree.column("ID", width=40, anchor="center")
    price_tree.column("Barcode", width=110)
    price_tree.column("Item Name", width=220)
    price_tree.column("Supplier", width=140)
    price_tree.column("Stock", width=80, anchor="center")
    price_tree.column("Price", width=100, anchor="e")
    price_tree.pack(padx=10, pady=5, fill="both", expand=True)

    def fetch_price_list():
        for row in price_tree.get_children():
            price_tree.delete(row)

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        q = p_search_var.get().strip().lower()

        cursor.execute(
            "SELECT item_id, barcode, item_name, supplier_name, quantity, price, unit FROM inventory"
        )
        for item in cursor.fetchall():
            if not q or any(q in str(col).lower() for col in item if col):
                price_tree.insert(
                    "",
                    tk.END,
                    values=(
                        item[0],
                        item[1] or "N/A",
                        item[2],
                        item[3] or "N/A",
                        item[4],
                        f"₱{item[5]:.2f}",
                    ),
                )
        conn.close()

    p_search_var.trace_add("write", lambda *args: fetch_price_list())

    def edit_price_dialog():
        if current_user_role != "Admin":
            messagebox.showerror(
                "Access Denied",
                "Permission Denied: Administrator access required to modify prices.",
            )
            return

        selected = price_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select an item to edit price.")
            return

        vals = price_tree.item(selected[0])["values"]
        item_id = vals[0]

        e_win = Toplevel(price_tab)
        e_win.title(f"Update Item #{item_id}")
        e_win.geometry("300x260")

        tk.Label(e_win, text="Barcode:").pack(pady=2)
        ent_bcode = tk.Entry(e_win)
        ent_bcode.insert(0, vals[1] if vals[1] != "N/A" else "")
        ent_bcode.pack()

        tk.Label(e_win, text="Unit Price (₱):").pack(pady=2)
        ent_prc = tk.Entry(e_win)
        ent_prc.insert(0, str(vals[5]).replace("₱", ""))
        ent_prc.pack()

        tk.Label(e_win, text="Stock Qty:").pack(pady=2)
        ent_stk = tk.Entry(e_win)
        ent_stk.insert(0, str(vals[4]))
        ent_stk.pack()

        def save_price():
            try:
                new_price = float(ent_prc.get().strip())
                new_stock = int(ent_stk.get().strip())
                new_bcode = ent_bcode.get().strip() or None

                conn = sqlite3.connect("users.db")
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE inventory SET barcode=?, price=?, quantity=? WHERE item_id=?",
                    (new_bcode, new_price, new_stock, item_id),
                )
                conn.commit()
                conn.close()

                fetch_price_list()
                e_win.destroy()
                messagebox.showinfo("Success", "Price catalog updated!")
            except ValueError:
                messagebox.showerror(
                    "Error",
                    "Enter valid numeric values for price and stock.",
                )

        tk.Button(
            e_win,
            text="Save Changes",
            command=save_price,
            bg="#4CAF50",
            fg="white",
        ).pack(pady=15)

    p_btn_frame = tk.Frame(price_tab)
    p_btn_frame.pack(pady=10)

    if current_user_role == "Admin":
        tk.Button(
            p_btn_frame,
            text="✏️ Edit Price/Stock",
            command=edit_price_dialog,
            bg="#ff9800",
            fg="white",
            width=15,
        ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        p_btn_frame,
        text="🔄 Refresh",
        command=fetch_price_list,
        bg="#2196F3",
        fg="white",
        width=12,
    ).pack(side=tk.LEFT, padx=5)

    fetch_price_list()


# End of POS & Price List Module

# End of POS & Price List Module

# ==========================================
# USER CONTROL & PERMISSION MANAGEMENT MODULE
# ==========================================
def open_db_manager(parent, current_user_role="Admin"):
    if current_user_role != "Admin":
        messagebox.showerror(
            "Access Denied", "Permission Denied: Administrator access required."
        )
        return

    db_win = Toplevel(parent)
    db_win.title("User Control & Management System")
    db_win.geometry("700x540")

    tk.Label(
        db_win,
        text="User Control & Permission Management",
        font=("Arial", 14, "bold"),
    ).pack(pady=8)

    search_frame = tk.Frame(db_win)
    search_frame.pack(fill="x", padx=15, pady=5)

    tk.Label(search_frame, text="🔍 Search User:").pack(side=tk.LEFT, padx=5)
    search_entry = tk.Entry(search_frame, width=25)
    search_entry.pack(side=tk.LEFT, padx=5)

    checked_items = {}

    tree = ttk.Treeview(
        db_win,
        columns=("Select", "Username", "Role", "Hashed Password"),
        show="headings",
        height=10,
    )
    tree.heading("Select", text="☑ Select")
    tree.heading("Username", text="Username")
    tree.heading("Role", text="Access Role")
    tree.heading("Hashed Password", text="Hashed Password (SHA-256)")

    tree.column("Select", width=70, anchor="center")
    tree.column("Username", width=130)
    tree.column("Role", width=90, anchor="center")
    tree.column("Hashed Password", width=310)
    tree.pack(padx=15, pady=5, fill="both", expand=True)

    def toggle_check(event):
        item_id = tree.identify_row(event.y)
        column = tree.identify_column(event.x)
        if item_id and column == "#1":
            vals = list(tree.item(item_id)["values"])
            if not vals:
                return
            username = vals[1]
            if username in checked_items:
                checked_items[username] = not checked_items[username]
                mark = "[✓]" if checked_items[username] else "[   ]"
                vals[0] = mark
                tree.item(item_id, values=vals)

    tree.bind("<Button-1>", toggle_check)

    def fetch_users(query=""):
        for row in tree.get_children():
            tree.delete(row)
        checked_items.clear()

        conn = sqlite3.connect("users.db")
        try:
            cursor = conn.cursor()
            if query:
                cursor.execute(
                    "SELECT username, password, role FROM users WHERE username LIKE ?",
                    ("%" + query + "%",),
                )
            else:
                cursor.execute("SELECT username, password, role FROM users")

            for user in cursor.fetchall():
                uname = user[0]
                role = user[2] if user[2] else "Staff"
                checked_items[uname] = False
                tree.insert("", tk.END, values=("[   ]", uname, role, user[1]))
        finally:
            conn.close()

    def show_saved_photo(photo_path):
        """Open and display a saved photo file if it exists."""
        if not photo_path:
            messagebox.showinfo("Photo", "No saved photo available.")
            return
        if not os.path.exists(photo_path):
            messagebox.showwarning("Photo", f"Saved photo not found:\n{photo_path}")
            return

        try:
            if Image is not None:
                img = Image.open(photo_path)
                img = img.copy()
                preview = Toplevel(db_win)
                preview.title("Saved Photo")
                preview.geometry("500x500")
                img = img.resize((420, 420), Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS)
                img_tk = ImageTk.PhotoImage(img)
                label = tk.Label(preview, image=img_tk)
                label.image = img_tk
                label.pack(fill="both", expand=True)
                return
        except Exception:
            pass

        try:
            if platform.system() == "Windows":
                os.startfile(photo_path)
            else:
                subprocess.Popen(["xdg-open", photo_path])
        except Exception:
            messagebox.showinfo("Photo", f"Photo saved at:\n{photo_path}")

    search_entry.bind(
        "<KeyRelease>", lambda e: fetch_users(search_entry.get().strip())
    )

    def set_all_checks(state=True):
        for item_id in tree.get_children():
            vals = list(tree.item(item_id)["values"])
            if vals:
                uname = vals[1]
                checked_items[uname] = state
                vals[0] = "[✓]" if state else "[   ]"
                tree.item(item_id, values=vals)

    def create_user_dialog():
        c_win = Toplevel(db_win)
        c_win.title("Create New User")
        c_win.geometry("300x250")

        tk.Label(c_win, text="Username:").pack(pady=2)
        e_user = tk.Entry(c_win, width=25)
        e_user.pack()

        tk.Label(c_win, text="Password:").pack(pady=2)
        e_pass = tk.Entry(c_win, width=25, show="*")
        e_pass.pack()

        tk.Label(c_win, text="Access Role:").pack(pady=2)
        cb_role = ttk.Combobox(
            c_win, values=["Staff", "Admin"], state="readonly", width=22
        )
        cb_role.current(0)
        cb_role.pack()

        def save_user():
            u = e_user.get().strip()
            p = e_pass.get()
            r = cb_role.get()
            if not u or not p:
                messagebox.showerror("Error", "Fields cannot be empty")
                return

            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    (u, hash_password(p), r),
                )
                conn.commit()
                fetch_users()
                c_win.destroy()
                messagebox.showinfo(
                    "Success", f"User '{u}' created with role '{r}'."
                )
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists.")
            finally:
                conn.close()

        tk.Button(
            c_win, text="Save User", command=save_user, bg="#4CAF50", fg="white"
        ).pack(pady=15)

    def update_user_dialog():
        selected_item = tree.selection()
        if not selected_item:
            messagebox.showwarning(
                "Selection Required", "Please select a user row to edit."
            )
            return

        vals = tree.item(selected_item[0])["values"]
        target_username = vals[1]
        current_role = vals[2]

        u_win = Toplevel(db_win)
        u_win.title(f"User Control: {target_username}")
        u_win.geometry("320x260")

        tk.Label(
            u_win,
            text=f"Edit User: {target_username}",
            font=("Arial", 11, "bold"),
        ).pack(pady=8)

        tk.Label(
            u_win, text="New Password (leave blank to keep current):"
        ).pack(pady=2)
        e_pass = tk.Entry(u_win, width=28, show="*")
        e_pass.pack(pady=2)

        tk.Label(u_win, text="Modify Role / Permission Level:").pack(pady=2)
        cb_role = ttk.Combobox(
            u_win, values=["Staff", "Admin"], state="readonly", width=25
        )
        cb_role.set(current_role)
        cb_role.pack(pady=2)

        def update_user():
            new_p = e_pass.get().strip()
            new_r = cb_role.get()

            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                if new_p:
                    cursor.execute(
                        "UPDATE users SET password=?, role=? WHERE username=?",
                        (hash_password(new_p), new_r, target_username),
                    )
                else:
                    cursor.execute(
                        "UPDATE users SET role=? WHERE username=?",
                        (new_r, target_username),
                    )

                conn.commit()
                fetch_users()
                u_win.destroy()
                messagebox.showinfo(
                    "Success", f"Updated settings for user '{target_username}'."
                )
            finally:
                conn.close()

        tk.Button(
            u_win,
            text="Save Changes",
            command=update_user,
            bg="#ff9800",
            fg="white",
            width=15,
        ).pack(pady=15)

    def delete_users():
        selected_users = [
            u for u, is_checked in checked_items.items() if is_checked
        ]

        if not selected_users:
            selected_item = tree.selection()
            if selected_item:
                selected_users.append(
                    tree.item(selected_item[0])["values"][1]
                )

        if not selected_users:
            messagebox.showwarning(
                "Warning", "Please check or select at least one user to delete."
            )
            return

        confirm_msg = f"Are you sure you want to delete {len(selected_users)} selected user(s)?\n\nUsers: {', '.join(selected_users)}"
        if messagebox.askyesno("Confirm Delete", confirm_msg):
            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                for user in selected_users:
                    cursor.execute("DELETE FROM users WHERE username=?", (user,))
                conn.commit()
                fetch_users()
                messagebox.showinfo(
                    "Success", "Selected user(s) deleted successfully."
                )
            finally:
                conn.close()

    check_bar = tk.Frame(db_win)
    check_bar.pack(fill="x", padx=15, pady=2)

    tk.Button(
        check_bar,
        text="☑ Select All",
        command=lambda: set_all_checks(True),
        width=12,
    ).pack(side=tk.LEFT, padx=2)

    tk.Button(
        check_bar,
        text="☐ Deselect All",
        command=lambda: set_all_checks(False),
        width=12,
    ).pack(side=tk.LEFT, padx=2)

    crud_bar = tk.Frame(db_win)
    crud_bar.pack(pady=12)

    tk.Button(
        crud_bar,
        text="➕ Add User",
        command=create_user_dialog,
        bg="#4CAF50",
        fg="white",
        width=12,
        font=("Arial", 9, "bold"),
    ).pack(side=tk.LEFT, padx=4)

    tk.Button(
        crud_bar,
        text="✏️ Edit & Role Control",
        command=update_user_dialog,
        bg="#ff9800",
        fg="white",
        width=18,
        font=("Arial", 9, "bold"),
    ).pack(side=tk.LEFT, padx=4)

    tk.Button(
        crud_bar,
        text="🗑️DeleteChecked",
        command=delete_users,
        bg="#f44336",
        fg="white",
        width=14,
        font=("Arial", 9, "bold"),
    ).pack(side=tk.LEFT, padx=4)

    tk.Button(
        crud_bar,
        text="🔄 Refresh",
        command=lambda: fetch_users(),
        bg="#2196F3",
        fg="white",
        width=10,
        font=("Arial", 9, "bold"),
    ).pack(side=tk.LEFT, padx=4)

    fetch_users()


# ==========================================
# SUPPLIER MANAGEMENT MODULE
# ==========================================
def open_supplier_window(parent=None, current_user_role="Admin", focus_tab=None):
    if current_user_role != "Admin":
        messagebox.showerror(
            "Access Denied",
            "Permission Denied: Administrator access required to manage suppliers.",
        )
        return

    sup_win = Toplevel(parent) if parent else Toplevel()
    sup_win.title("Supplier Management")
    sup_win.geometry("950x620")

    notebook = ttk.Notebook(sup_win)
    notebook.pack(fill="both", expand=True, padx=10, pady=(8, 10))

    suppliers_tab = ttk.Frame(notebook)
    deliveries_tab = ttk.Frame(notebook)
    notebook.add(suppliers_tab, text="Suppliers")
    notebook.add(deliveries_tab, text="Delivery Details")

    tk.Label(suppliers_tab, text="Manage Suppliers", font=("Arial", 14, "bold")).pack(pady=5)

    search_frame = tk.Frame(suppliers_tab)
    search_frame.pack(fill=tk.X, padx=10, pady=5)

    tk.Label(search_frame, text="Search Supplier:", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
    search_var = tk.StringVar()
    search_entry = tk.Entry(search_frame, textvariable=search_var, width=35)
    search_entry.pack(side=tk.LEFT, padx=5)

    tree = ttk.Treeview(
        suppliers_tab,
        columns=("ID", "Name", "Contact Person", "Phone", "Email", "Address"),
        show="headings",
        height=10,
    )
    tree.heading("ID", text="ID")
    tree.heading("Name", text="Supplier Name")
    tree.heading("Contact Person", text="Contact Person")
    tree.heading("Phone", text="Phone")
    tree.heading("Email", text="Email")
    tree.heading("Address", text="Address")

    tree.column("ID", width=40, anchor="center")
    tree.column("Name", width=130)
    tree.column("Contact Person", width=110)
    tree.column("Phone", width=90)
    tree.column("Email", width=130)
    tree.column("Address", width=150)
    tree.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

    def fetch_suppliers():
        for row in tree.get_children():
            tree.delete(row)
        conn = sqlite3.connect("users.db")
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT supplier_id, name, contact_person, phone, email, address FROM suppliers"
            )
            for item in cursor.fetchall():
                tree.insert("", tk.END, values=item)
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to fetch suppliers: {e}")
        finally:
            conn.close()

    def filter_suppliers(*args):
        query = search_var.get().strip().lower()
        for row in tree.get_children():
            tree.delete(row)

        conn = sqlite3.connect("users.db")
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT supplier_id, name, contact_person, phone, email, address FROM suppliers"
            )
            records = cursor.fetchall()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to fetch suppliers: {e}")
            records = []
        finally:
            conn.close()

        for item in records:
            if any(query in str(field).lower() for field in item if field):
                tree.insert("", tk.END, values=item)

    search_var.trace_add("write", filter_suppliers)

    def clear_search():
        search_var.set("")
        fetch_suppliers()

    tk.Button(search_frame, text="Clear", command=clear_search, width=8).pack(side=tk.LEFT, padx=5)

    def add_supplier_dialog():
        add_win = Toplevel(sup_win)
        add_win.title("Add New Supplier")
        add_win.geometry("320x340")

        tk.Label(add_win, text="Supplier Name:").pack(pady=2)
        ent_name = tk.Entry(add_win, width=30)
        ent_name.pack()

        tk.Label(add_win, text="Contact Person:").pack(pady=2)
        ent_contact = tk.Entry(add_win, width=30)
        ent_contact.pack()

        tk.Label(add_win, text="Phone:").pack(pady=2)
        ent_phone = tk.Entry(add_win, width=30)
        ent_phone.pack()

        tk.Label(add_win, text="Email:").pack(pady=2)
        ent_email = tk.Entry(add_win, width=30)
        ent_email.pack()

        tk.Label(add_win, text="Address:").pack(pady=2)
        ent_address = tk.Entry(add_win, width=30)
        ent_address.pack()

        def save_new_supplier():
            name = ent_name.get().strip()
            if not name:
                messagebox.showerror("Error", "Supplier Name is required.")
                return

            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO suppliers (name, contact_person, phone, email, address) VALUES (?, ?, ?, ?, ?)",
                    (
                        name,
                        ent_contact.get().strip(),
                        ent_phone.get().strip(),
                        ent_email.get().strip(),
                        ent_address.get().strip(),
                    ),
                )
                conn.commit()
                fetch_suppliers()
                add_win.destroy()
                messagebox.showinfo("Success", "Supplier added successfully!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A supplier with this name already exists.")
            finally:
                conn.close()

        tk.Button(add_win, text="Save Supplier", command=save_new_supplier, bg="#4CAF50", fg="white").pack(pady=15)

    def edit_supplier_dialog():
        selected_items = tree.selection()
        if not selected_items:
            messagebox.showwarning("Selection Required", "Select a supplier to edit.")
            return

        values = tree.item(selected_items[0])["values"]
        sup_id = values[0]

        edit_win = Toplevel(sup_win)
        edit_win.title(f"Edit Supplier #{sup_id}")
        edit_win.geometry("320x340")

        tk.Label(edit_win, text="Supplier Name:").pack(pady=2)
        ent_name = tk.Entry(edit_win, width=30)
        ent_name.insert(0, str(values[1]))
        ent_name.pack()

        tk.Label(edit_win, text="Contact Person:").pack(pady=2)
        ent_contact = tk.Entry(edit_win, width=30)
        ent_contact.insert(0, str(values[2]))
        ent_contact.pack()

        tk.Label(edit_win, text="Phone:").pack(pady=2)
        ent_phone = tk.Entry(edit_win, width=30)
        ent_phone.insert(0, str(values[3]))
        ent_phone.pack()

        tk.Label(edit_win, text="Email:").pack(pady=2)
        ent_email = tk.Entry(edit_win, width=30)
        ent_email.insert(0, str(values[4]))
        ent_email.pack()

        tk.Label(edit_win, text="Address:").pack(pady=2)
        ent_address = tk.Entry(edit_win, width=30)
        ent_address.insert(0, str(values[5]))
        ent_address.pack()

        def update_supplier():
            name = ent_name.get().strip()
            if not name:
                messagebox.showerror("Error", "Supplier Name is required.")
                return

            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                old_name = str(values[1])
                if old_name != name:
                    cursor.execute(
                        "UPDATE inventory SET supplier_name=? WHERE supplier_name=?",
                        (name, old_name),
                    )

                cursor.execute(
                    """UPDATE suppliers 
                       SET name=?, contact_person=?, phone=?, email=?, address=? 
                       WHERE supplier_id=?""",
                    (
                        name,
                        ent_contact.get().strip(),
                        ent_phone.get().strip(),
                        ent_email.get().strip(),
                        ent_address.get().strip(),
                        sup_id,
                    ),
                )
                conn.commit()
                fetch_suppliers()
                edit_win.destroy()
                messagebox.showinfo("Success", "Supplier updated successfully!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A supplier with this name already exists.")
            finally:
                conn.close()

        tk.Button(edit_win, text="Update Supplier", command=update_supplier, bg="#ff9800", fg="white").pack(pady=15)

    def delete_supplier():
        selected_items = tree.selection()
        if not selected_items:
            messagebox.showwarning("Selection Required", "Select a supplier to delete.")
            return

        sup_id = tree.item(selected_items[0])["values"][0]
        sup_name = tree.item(selected_items[0])["values"][1]

        if messagebox.askyesno("Confirm", f"Are you sure you want to delete supplier '{sup_name}'?"):
            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM supplier_account_payables WHERE supplier_id=?", (sup_id,))
                cursor.execute("DELETE FROM supplier_account_receivables WHERE supplier_id=?", (sup_id,))
                cursor.execute("DELETE FROM supplier_delivery_records WHERE supplier_id=?", (sup_id,))
                cursor.execute("DELETE FROM suppliers WHERE supplier_id=?", (sup_id,))
                conn.commit()
                fetch_suppliers()
                fetch_delivery_records()
                messagebox.showinfo("Success", "Supplier deleted successfully.")
            finally:
                conn.close()

    def create_supplier_ledger_record():
        selected_items = tree.selection()
        if not selected_items:
            messagebox.showwarning("Selection Required", "Select a supplier first.")
            return

        supplier_id = tree.item(selected_items[0])["values"][0]
        supplier_name = tree.item(selected_items[0])["values"][1]

        record_win = Toplevel(sup_win)
        record_win.title(f"Supplier Ledger: {supplier_name}")
        record_win.geometry("420x360")

        tk.Label(record_win, text="Record Type:", font=("Arial", 10, "bold")).pack(pady=(12, 2))
        record_type = tk.StringVar(value="Account Payable")
        type_combo = ttk.Combobox(record_win, textvariable=record_type, values=["Account Payable", "Account Receivable"], state="readonly", width=30)
        type_combo.pack()

        tk.Label(record_win, text="Reference No:").pack(pady=(10, 2))
        ref_entry = tk.Entry(record_win, width=30)
        ref_entry.pack()

        tk.Label(record_win, text="Description:").pack(pady=(10, 2))
        desc_entry = tk.Entry(record_win, width=30)
        desc_entry.pack()

        tk.Label(record_win, text="Amount:").pack(pady=(10, 2))
        amount_entry = tk.Entry(record_win, width=30)
        amount_entry.pack()

        tk.Label(record_win, text="Due Date (YYYY-MM-DD, optional):").pack(pady=(10, 2))
        due_date_entry = tk.Entry(record_win, width=30)
        due_date_entry.pack()

        tk.Label(record_win, text="Status:").pack(pady=(10, 2))
        status_var = tk.StringVar(value="Open")
        status_combo = ttk.Combobox(record_win, textvariable=status_var, values=["Open", "Partial", "Paid", "Overdue"], state="readonly", width=30)
        status_combo.pack()

        def save_ledger_entry():
            try:
                amount = float(amount_entry.get().strip() or 0)
            except ValueError:
                messagebox.showerror("Invalid Amount", "Please enter a valid numeric amount.", parent=record_win)
                return

            kind = "AP" if record_type.get() == "Account Payable" else "AR"
            due_date = due_date_entry.get().strip() or None
            if due_date:
                try:
                    datetime.strptime(due_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Invalid Date", "Use YYYY-MM-DD for the due date.", parent=record_win)
                    return

            try:
                create_supplier_ledger_entry(
                    supplier_id=supplier_id,
                    record_type=kind,
                    amount=amount,
                    description=desc_entry.get().strip() or "Supplier ledger entry",
                    reference_no=ref_entry.get().strip(),
                    due_date=due_date,
                    status=status_var.get(),
                )
                record_win.destroy()
                messagebox.showinfo("Success", f"{record_type.get()} record created for supplier '{supplier_name}'.")
            except ValueError as exc:
                messagebox.showerror("Error", str(exc), parent=record_win)

        tk.Button(record_win, text="Save Record", command=save_ledger_entry, bg="#4CAF50", fg="white", width=15).pack(pady=15)

    btn_frame = tk.Frame(suppliers_tab)
    btn_frame.pack(pady=10)

    tk.Button(btn_frame, text="Add New Supplier", command=add_supplier_dialog, bg="#4CAF50", fg="white", width=14).pack(side=tk.LEFT, padx=3)
    tk.Button(btn_frame, text="✏️ Edit Supplier", command=edit_supplier_dialog, bg="#ff9800", fg="white", width=14).pack(side=tk.LEFT, padx=3)
    tk.Button(btn_frame, text="Delete Supplier", command=delete_supplier, bg="#f44336", fg="white", width=14).pack(side=tk.LEFT, padx=3)
    tk.Button(btn_frame, text="🧾 AP/AR Record", command=create_supplier_ledger_record, bg="#607D8B", fg="white", width=16).pack(side=tk.LEFT, padx=3)
    tk.Button(btn_frame, text="Refresh List", command=fetch_suppliers, bg="#2196F3", fg="white", width=12).pack(side=tk.LEFT, padx=3)

    delivery_search_frame = tk.Frame(deliveries_tab)
    delivery_search_frame.pack(fill=tk.X, padx=10, pady=(8, 4))
    tk.Label(delivery_search_frame, text="Search Delivery:", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
    delivery_search_var = tk.StringVar()
    tk.Entry(delivery_search_frame, textvariable=delivery_search_var, width=30).pack(side=tk.LEFT)

    delivery_tree = ttk.Treeview(
        deliveries_tab,
        columns=("ID", "Supplier", "Item", "Quantity", "Date", "Status", "Received By", "Notes"),
        show="headings",
        height=12,
    )
    for column, title in {
        "ID": "ID",
        "Supplier": "Supplier",
        "Item": "Item",
        "Quantity": "Qty",
        "Date": "Date",
        "Status": "Status",
        "Received By": "Received By",
        "Notes": "Notes",
    }.items():
        delivery_tree.heading(column, text=title)
    delivery_tree.column("ID", width=50, anchor="center")
    delivery_tree.column("Supplier", width=150, anchor="w")
    delivery_tree.column("Item", width=180, anchor="w")
    delivery_tree.column("Quantity", width=80, anchor="center")
    delivery_tree.column("Date", width=110, anchor="center")
    delivery_tree.column("Status", width=100, anchor="center")
    delivery_tree.column("Received By", width=120, anchor="w")
    delivery_tree.column("Notes", width=180, anchor="w")
    delivery_tree.pack(padx=10, pady=(0, 5), fill=tk.BOTH, expand=True)

    def fetch_delivery_records():
        for row in delivery_tree.get_children():
            delivery_tree.delete(row)
        conn = sqlite3.connect("users.db")
        try:
            query = delivery_search_var.get().strip().lower()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT delivery_id, supplier_name, item_name, quantity, delivery_date, status, received_by, notes
                FROM supplier_delivery_records
                ORDER BY delivery_date DESC, delivery_id DESC
                """
            )
            rows = cursor.fetchall()
        finally:
            conn.close()

        for row in rows:
            delivery_id, supplier_name, item_name, quantity, delivery_date, status, received_by, notes = row
            if not query or any(query in str(value).lower() for value in row if value is not None):
                delivery_tree.insert(
                    "",
                    tk.END,
                    values=(delivery_id, supplier_name or "N/A", item_name or "N/A", quantity, delivery_date or "N/A", status or "Received", received_by or "N/A", notes or ""),
                )

    delivery_search_var.trace_add("write", lambda *args: fetch_delivery_records())

    def record_delivery_dialog():
        dlg = Toplevel(sup_win)
        dlg.title("Record Supplier Delivery")
        dlg.geometry("520x500")

        conn = sqlite3.connect("users.db")
        suppliers = conn.execute("SELECT name FROM suppliers ORDER BY name").fetchall()
        conn.close()
        supplier_names = [name[0] for name in suppliers]

        tk.Label(dlg, text="Supplier:").pack(pady=(10, 2))
        supplier_var = tk.StringVar()
        supplier_combo = ttk.Combobox(dlg, textvariable=supplier_var, values=supplier_names, state="readonly", width=32)
        if supplier_names:
            supplier_combo.set(supplier_names[0])
        supplier_combo.pack()

        tk.Label(dlg, text="Item Name / Barcode:").pack(pady=(10, 2))
        item_entry_frame = tk.Frame(dlg)
        item_entry_frame.pack()
        item_name_entry = tk.Entry(item_entry_frame, width=35)
        item_name_entry.pack(side=tk.LEFT)

        item_search_frame = tk.Frame(dlg)
        item_search_frame.pack(fill="x", padx=12, pady=(8, 0))
        tk.Label(item_search_frame, text="Search inventory by item name or barcode:").pack(side=tk.LEFT)
        delivery_item_search_var = tk.StringVar()
        delivery_item_search_entry = tk.Entry(
            item_search_frame, textvariable=delivery_item_search_var, width=28
        )
        delivery_item_search_entry.pack(side=tk.LEFT, padx=6)

        def finish_delivery_barcode_scan(event=None):
            barcode_value = item_name_entry.get().strip()
            if not barcode_value:
                return "break"
            try:
                with sqlite3.connect("users.db") as connection:
                    existing = connection.execute(
                        "SELECT item_name FROM inventory WHERE barcode = ? COLLATE NOCASE "
                        "OR item_name = ? COLLATE NOCASE LIMIT 1",
                        (barcode_value, barcode_value),
                    ).fetchone()
            except sqlite3.Error as error:
                messagebox.showerror("Inventory Error", f"Could not look up barcode: {error}", parent=dlg)
                return "break"

            if existing:
                item_name_entry.delete(0, tk.END)
                item_name_entry.insert(0, existing[0])
                quantity_entry.focus_set()
            else:
                open_item_lookup_dialog(
                    initial_query=barcode_value,
                    create_if_missing=True,
                    initial_stock=0,
                )
            return "break"

        def start_delivery_barcode_scan():
            item_name_entry.delete(0, tk.END)
            item_name_entry.bind("<Return>", finish_delivery_barcode_scan)
            item_name_entry.bind("<KP_Enter>", finish_delivery_barcode_scan)
            item_name_entry.focus_set()
            messagebox.showinfo(
                "Scan Barcode",
                "Scan the barcode into the focused item field. The scanner should send Enter when finished.",
                parent=dlg,
            )

        def open_item_lookup_dialog(initial_query=None, create_if_missing=False, initial_stock=None):
            lookup_win = Toplevel(dlg)
            lookup_win.title("Search Item / Barcode")
            lookup_win.geometry("660x420")
            lookup_win.transient(dlg)
            lookup_win.grab_set()

            search_row = tk.Frame(lookup_win)
            search_row.pack(fill="x", padx=10, pady=(10, 6))
            tk.Label(search_row, text="Search item name or barcode:").pack(side=tk.LEFT)
            search_var = tk.StringVar(value=initial_query if initial_query is not None else item_name_entry.get().strip())
            search_entry = tk.Entry(search_row, textvariable=search_var, width=28)
            search_entry.pack(side=tk.LEFT, padx=(8, 6))

            def refresh_inventory_matches():
                query = (search_var.get() or "").strip()
                for child in match_tree.get_children():
                    match_tree.delete(child)
                if not query:
                    match_tree.insert("", tk.END, values=("Type an item name or barcode to search.", "", "", "", "", ""))
                    return

                with sqlite3.connect("users.db") as connection:
                    rows = connection.execute(
                        """
                        SELECT item_id, barcode, item_name, supplier_name, quantity, price
                        FROM inventory
                        WHERE LOWER(item_name) LIKE ? OR (barcode IS NOT NULL AND LOWER(barcode) LIKE ?)
                        ORDER BY item_name COLLATE NOCASE ASC
                        """,
                        (f"%{query.lower()}%", f"%{query.lower()}%"),
                    ).fetchall()

                if not rows:
                    match_tree.insert("", tk.END, values=("No matching items found", "", "", "", "", ""))
                    return

                for item_id, barcode, item_name, supplier_name, quantity, price in rows:
                    match_tree.insert(
                        "",
                        tk.END,
                        values=(item_id, barcode or "N/A", item_name, supplier_name or "N/A", quantity, f"₱{float(price or 0):.2f}"),
                    )

            match_tree = ttk.Treeview(
                lookup_win,
                columns=("ID", "Barcode", "Item Name", "Supplier", "Stock", "Price"),
                show="headings",
                height=10,
            )
            for column, title in {
                "ID": "ID",
                "Barcode": "Barcode",
                "Item Name": "Item Name",
                "Supplier": "Supplier",
                "Stock": "Stock",
                "Price": "Price",
            }.items():
                match_tree.heading(column, text=title)
            match_tree.column("ID", width=60, anchor="center")
            match_tree.column("Barcode", width=120, anchor="center")
            match_tree.column("Item Name", width=220)
            match_tree.column("Supplier", width=140)
            match_tree.column("Stock", width=80, anchor="center")
            match_tree.column("Price", width=100, anchor="e")
            match_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

            def use_selected_item():
                selected = match_tree.selection()
                if not selected:
                    messagebox.showwarning("Selection Required", "Select an item from the list first.", parent=lookup_win)
                    return
                values = match_tree.item(selected[0], "values")
                item_name = values[2]
                if item_name and item_name != "No matching items found":
                    item_name_entry.delete(0, tk.END)
                    item_name_entry.insert(0, item_name)
                    lookup_win.destroy()

            def create_new_inventory_item():
                new_item_win = Toplevel(lookup_win)
                new_item_win.title("Create New Inventory Item")
                new_item_win.geometry("360x320")
                new_item_win.transient(lookup_win)
                new_item_win.grab_set()

                tk.Label(new_item_win, text="Item Name:").pack(pady=(10, 2))
                # When a scanned barcode is not found, keep it in the barcode
                # field and let the user enter the new item's name.
                item_name_var = tk.StringVar(value="" if create_if_missing else (search_var.get() or "").strip())
                item_name_field = tk.Entry(new_item_win, textvariable=item_name_var, width=30)
                item_name_field.pack()

                tk.Label(new_item_win, text="Barcode (optional):").pack(pady=(8, 2))
                barcode_var = tk.StringVar(value=(search_var.get() or "").strip())
                barcode_field = tk.Entry(new_item_win, textvariable=barcode_var, width=30)
                barcode_field.pack()

                tk.Label(new_item_win, text="Supplier:").pack(pady=(8, 2))
                supplier_name_var = tk.StringVar(value=supplier_var.get().strip())
                supplier_field = tk.Entry(new_item_win, textvariable=supplier_name_var, width=30)
                supplier_field.pack()

                tk.Label(new_item_win, text="Initial Stock Quantity:").pack(pady=(8, 2))
                stock_default = (quantity_entry.get().strip() or "0") if initial_stock is None else str(initial_stock)
                stock_var = tk.StringVar(value=stock_default)
                stock_field = tk.Entry(new_item_win, textvariable=stock_var, width=30)
                stock_field.pack()

                tk.Label(new_item_win, text="Unit Price (₱):").pack(pady=(8, 2))
                unit_price_var = tk.StringVar(value="0.00")
                unit_price_field = tk.Entry(new_item_win, textvariable=unit_price_var, width=30)
                unit_price_field.pack()

                tk.Label(new_item_win, text="Purchase Price / Unit Cost (₱):").pack(pady=(8, 2))
                purchase_price_var = tk.StringVar(value="0.00")
                purchase_price_field = tk.Entry(new_item_win, textvariable=purchase_price_var, width=30)
                purchase_price_field.pack()

                def save_new_item():
                    name = item_name_var.get().strip()
                    if not name:
                        messagebox.showerror("Error", "Item name is required.", parent=new_item_win)
                        return
                    try:
                        stock_value = int(float(stock_var.get().strip() or 0))
                        unit_price_value = float(unit_price_var.get().strip() or 0.0)
                        purchase_price_value = float(purchase_price_var.get().strip() or 0.0)
                    except ValueError:
                        messagebox.showerror("Error", "Stock, unit price, and purchase price must be valid numbers.", parent=new_item_win)
                        return

                    barcode_value = (barcode_var.get() or "").strip()
                    supplier_value = (supplier_name_var.get() or supplier_var.get()).strip()
                    try:
                        upsert_inventory_item_for_delivery(
                            item_name=name,
                            supplier_name=supplier_value or supplier_var.get().strip(),
                            quantity=stock_value,
                            unit_price=unit_price_value,
                            purchase_price=purchase_price_value,
                            barcode=barcode_value,
                            mode="add",
                        )
                    except ValueError as exc:
                        messagebox.showerror("Error", str(exc), parent=new_item_win)
                        return

                    item_name_entry.delete(0, tk.END)
                    item_name_entry.insert(0, name)
                    new_item_win.destroy()
                    lookup_win.destroy()
                    messagebox.showinfo("Success", f"Inventory item '{name}' was created and stock was updated.", parent=dlg)

                def update_inventory_item():
                    name = item_name_var.get().strip()
                    if not name:
                        messagebox.showerror("Error", "Item name is required.", parent=new_item_win)
                        return
                    try:
                        stock_value = int(float(stock_var.get().strip() or 0))
                        unit_price_value = float(unit_price_var.get().strip() or 0.0)
                        purchase_price_value = float(purchase_price_var.get().strip() or 0.0)
                    except ValueError:
                        messagebox.showerror("Error", "Stock, unit price, and purchase price must be valid numbers.", parent=new_item_win)
                        return

                    barcode_value = (barcode_var.get() or "").strip()
                    supplier_value = (supplier_name_var.get() or supplier_var.get()).strip()
                    try:
                        upsert_inventory_item_for_delivery(
                            item_name=name,
                            supplier_name=supplier_value or supplier_var.get().strip(),
                            quantity=stock_value,
                            unit_price=unit_price_value,
                            purchase_price=purchase_price_value,
                            barcode=barcode_value,
                            mode="set",
                        )
                    except ValueError as exc:
                        messagebox.showerror("Error", str(exc), parent=new_item_win)
                        return

                    item_name_entry.delete(0, tk.END)
                    item_name_entry.insert(0, name)
                    new_item_win.destroy()
                    lookup_win.destroy()
                    messagebox.showinfo("Success", f"Inventory item '{name}' was updated.", parent=dlg)

                for entry_widget in (
                    item_name_field,
                    barcode_field,
                    supplier_field,
                    stock_field,
                    unit_price_field,
                    purchase_price_field,
                ):
                    entry_widget.bind("<Return>", lambda event=None: save_new_item())
                    entry_widget.bind("<KP_Enter>", lambda event=None: save_new_item())

                barcode_var.set((search_var.get() or "").strip())
                new_item_win.bind("<Return>", lambda event=None: save_new_item())
                new_item_win.bind("<KP_Enter>", lambda event=None: save_new_item())

                item_action_row = tk.Frame(new_item_win)
                item_action_row.pack(pady=15)
                tk.Button(
                    item_action_row,
                    text="Add & Save Item",
                    command=save_new_item,
                    bg="#4CAF50",
                    fg="white",
                    width=18,
                ).pack(side=tk.LEFT, padx=4)
                tk.Button(
                    item_action_row,
                    text="Update Inventory",
                    command=update_inventory_item,
                    bg="#2196F3",
                    fg="white",
                    width=18,
                ).pack(side=tk.LEFT, padx=4)

            tk.Button(search_row, text="Search", command=refresh_inventory_matches, width=10).pack(side=tk.LEFT, padx=(0, 6))
            tk.Button(search_row, text="Create New Item", command=create_new_inventory_item, width=14, bg="#FF9800", fg="white").pack(side=tk.LEFT)
            tk.Button(lookup_win, text="Use Selected Item", command=use_selected_item, bg="#2196F3", fg="white", width=16).pack(side=tk.BOTTOM, pady=(0, 10))
            search_entry.bind("<Return>", lambda event=None: refresh_inventory_matches())
            search_var.trace_add("write", lambda *_: refresh_inventory_matches())
            match_tree.bind("<Double-Button-1>", lambda _event: use_selected_item())
            refresh_inventory_matches()

            def receive_item_lookup_on_enter(event=None):
                query_value = (search_var.get() or "").strip()
                if not query_value:
                    return
                with sqlite3.connect("users.db") as connection:
                    existing = connection.execute(
                        """
                        SELECT item_id, item_name, barcode, quantity, price
                        FROM inventory
                        WHERE LOWER(item_name) = LOWER(?)
                           OR (barcode IS NOT NULL AND LOWER(barcode) = LOWER(?))
                        ORDER BY CASE WHEN LOWER(item_name) = LOWER(?) THEN 0 ELSE 1 END
                        LIMIT 1
                        """,
                        (query_value, query_value, query_value),
                    ).fetchone()
                if existing:
                    item_name_entry.delete(0, tk.END)
                    item_name_entry.insert(0, existing[1])
                    lookup_win.destroy()
                    return
                create_new_inventory_item()

            search_entry.bind("<Double-Button-1>", receive_item_lookup_on_enter)
            if create_if_missing:
                create_new_inventory_item()

        def search_delivery_inventory(event=None):
            query = delivery_item_search_var.get().strip()
            if not query:
                messagebox.showwarning(
                    "Search Required", "Enter an item name or barcode to search.", parent=dlg
                )
                return "break"
            open_item_lookup_dialog(initial_query=query)
            return "break"

        tk.Button(
            item_search_frame,
            text="Search",
            command=search_delivery_inventory,
            width=9,
        ).pack(side=tk.LEFT)
        delivery_item_search_entry.bind("<Return>", search_delivery_inventory)
        delivery_item_search_entry.bind("<KP_Enter>", search_delivery_inventory)

        def upsert_inventory_item_for_delivery(item_name, supplier_name, quantity, unit_price=0.0, purchase_price=0.0, barcode=None, mode="add"):
            """Create or update an inventory item while recording a supplier delivery."""
            item_name = (item_name or "").strip()
            barcode = (barcode or "").strip()
            if not item_name:
                raise ValueError("Item name is required.")

            with sqlite3.connect("users.db") as connection:
                existing = connection.execute(
                    """
                    SELECT item_id, quantity, price, purchase_price, barcode
                    FROM inventory
                    WHERE LOWER(item_name) = LOWER(?)
                       OR (? != '' AND barcode IS NOT NULL AND LOWER(barcode) = LOWER(?))
                    ORDER BY CASE WHEN LOWER(item_name) = LOWER(?) THEN 0 ELSE 1 END
                    LIMIT 1
                    """,
                    (item_name, barcode, barcode, item_name),
                ).fetchone()

                if existing:
                    current_qty = int(float(existing[1] or 0))
                    next_qty = current_qty + int(float(quantity)) if mode == "add" else int(float(quantity))
                    connection.execute(
                        """
                        UPDATE inventory
                        SET barcode = COALESCE(?, barcode),
                            item_name = ?,
                            supplier_name = ?,
                            quantity = ?,
                            price = ?,
                            purchase_price = ?
                        WHERE item_id = ?
                        """,
                        (
                            barcode or existing[4],
                            item_name,
                            supplier_name or "N/A",
                            next_qty,
                            float(unit_price or 0.0) if unit_price is not None else float(existing[2] or 0.0),
                            float(purchase_price or 0.0) if purchase_price is not None else float(existing[3] or 0.0),
                            existing[0],
                        ),
                    )
                    connection.commit()
                    return existing[0]

                connection.execute(
                    "INSERT INTO inventory (barcode, item_name, supplier_name, quantity, price, purchase_price) VALUES (?, ?, ?, ?, ?, ?)",
                    (barcode or None, item_name, supplier_name or "N/A", int(float(quantity)), float(unit_price or 0.0), float(purchase_price or 0.0)),
                )
                connection.commit()
                inserted_id = connection.execute("SELECT last_insert_rowid() ").fetchone()[0]
                return inserted_id

        item_name_entry.bind("<Return>", finish_delivery_barcode_scan)
        item_name_entry.bind("<KP_Enter>", finish_delivery_barcode_scan)
        tk.Button(item_entry_frame, text="Select / Add Item", command=open_item_lookup_dialog, width=16, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=6)
        tk.Button(item_entry_frame, text="📷 Scan Barcode", command=start_delivery_barcode_scan, width=15, bg="#00897B", fg="white").pack(side=tk.LEFT, padx=4)

        tk.Label(dlg, text="Quantity:").pack(pady=(10, 2))
        quantity_entry = tk.Entry(dlg, width=32)
        quantity_entry.pack()

        tk.Label(dlg, text="Delivery Date (YYYY-MM-DD):").pack(pady=(10, 2))
        date_entry = tk.Entry(dlg, width=32)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        date_entry.pack()

        tk.Label(dlg, text="Received By:").pack(pady=(10, 2))
        receiver_entry = tk.Entry(dlg, width=32)
        receiver_entry.pack()

        tk.Label(dlg, text="Status:").pack(pady=(10, 2))
        status_var = tk.StringVar(value="Received")
        status_combo = ttk.Combobox(dlg, textvariable=status_var, values=["Received", "Pending", "Returned"], state="readonly", width=32)
        status_combo.pack()

        tk.Label(dlg, text="Notes:").pack(pady=(10, 2))
        notes_entry = tk.Entry(dlg, width=32)
        notes_entry.pack()

        def save_delivery():
            supplier_name = supplier_var.get().strip()
            item_name = item_name_entry.get().strip()
            if not supplier_name or not item_name:
                messagebox.showerror("Error", "Supplier and item name are required.", parent=dlg)
                return
            try:
                qty = float(quantity_entry.get().strip() or 0)
            except ValueError:
                messagebox.showerror("Error", "Quantity must be a valid number.", parent=dlg)
                return
            if qty <= 0:
                messagebox.showerror("Error", "Quantity must be greater than zero.", parent=dlg)
                return
            delivery_date = date_entry.get().strip() or datetime.now().strftime("%Y-%m-%d")
            try:
                datetime.strptime(delivery_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Error", "Use YYYY-MM-DD for delivery date.", parent=dlg)
                return

            conn = sqlite3.connect("users.db")
            try:
                supplier_row = conn.execute("SELECT supplier_id FROM suppliers WHERE name = ?", (supplier_name,)).fetchone()
                if supplier_row is None:
                    messagebox.showerror("Error", f"Supplier '{supplier_name}' was not found.", parent=dlg)
                    return

                existing_item = conn.execute(
                    """
                    SELECT item_id, item_name, barcode, quantity, price, purchase_price
                    FROM inventory
                    WHERE LOWER(item_name) = LOWER(?)
                       OR (barcode IS NOT NULL AND LOWER(barcode) = LOWER(?))
                    ORDER BY CASE WHEN LOWER(item_name) = LOWER(?) THEN 0 ELSE 1 END
                    LIMIT 1
                    """,
                    (item_name, item_name, item_name),
                ).fetchone()

                if existing_item:
                    conn.execute(
                        "UPDATE inventory SET supplier_name = ?, quantity = quantity + ?, purchase_price = COALESCE(purchase_price, 0) WHERE item_id = ?",
                        (supplier_name, qty, existing_item[0]),
                    )
                else:
                    if messagebox.askyesno(
                        "Create New Item",
                        f"No inventory item matched '{item_name}'. Do you want to create it now?",
                        parent=dlg,
                    ):
                        unit_price_value = simpledialog.askfloat("Unit Price", "Enter unit price (₱):", parent=dlg, minvalue=0.0, initialvalue=0.0)
                        if unit_price_value is None:
                            return
                        purchase_price_value = simpledialog.askfloat(
                            "Purchase Price",
                            "Enter purchase price / unit cost (₱):",
                            parent=dlg,
                            minvalue=0.0,
                            initialvalue=0.0,
                        )
                        if purchase_price_value is None:
                            return
                        conn.execute(
                            "INSERT INTO inventory (barcode, item_name, supplier_name, quantity, price, purchase_price) VALUES (?, ?, ?, ?, ?, ?)",
                            (None, item_name, supplier_name, qty, unit_price_value, purchase_price_value),
                        )
                    else:
                        messagebox.showwarning("Inventory Update Required", "Delivery was not saved because the item does not exist in inventory.", parent=dlg)
                        return

                # Persist the delivery item to the inventory table even when the
                # item is created in the lookup dialog or edited inline.
                conn.execute(
                    """
                    INSERT INTO inventory (barcode, item_name, supplier_name, quantity, price, purchase_price)
                    SELECT ?, ?, ?, ?, ?, ?
                    WHERE NOT EXISTS (
                        SELECT 1 FROM inventory WHERE LOWER(item_name) = LOWER(?)
                    )
                    """,
                    (None, item_name, supplier_name, qty, 0.0, 0.0, item_name),
                )

                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO supplier_delivery_records (supplier_id, supplier_name, item_name, quantity, delivery_date, status, received_by, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        supplier_row[0],
                        supplier_name,
                        item_name,
                        qty,
                        delivery_date,
                        status_var.get(),
                        receiver_entry.get().strip() or "N/A",
                        notes_entry.get().strip(),
                    ),
                )
                conn.commit()
                fetch_delivery_records()
                dlg.destroy()
                messagebox.showinfo("Success", "Delivery record saved successfully.")
            finally:
                conn.close()

        tk.Button(dlg, text="Save Delivery", command=save_delivery, bg="#4CAF50", fg="white", width=16).pack(pady=15)

    delivery_btn_frame = tk.Frame(deliveries_tab)
    delivery_btn_frame.pack(pady=(0, 8))
    tk.Button(delivery_btn_frame, text="Record Delivery", command=record_delivery_dialog, bg="#4CAF50", fg="white", width=16).pack(side=tk.LEFT, padx=5)
    tk.Button(delivery_btn_frame, text="Refresh", command=fetch_delivery_records, bg="#2196F3", fg="white", width=12).pack(side=tk.LEFT, padx=5)

    fetch_suppliers()
    fetch_delivery_records()

    if focus_tab and str(focus_tab).lower() in {"deliveries", "delivery", "delivery details"}:
        try:
            notebook.select(deliveries_tab)
        except Exception:
            pass


# ==========================================
# ACCOUNTING MODULE (INCOME STATEMENT)
# ==========================================
def open_accounting_window(parent=None, current_user_role=None):
    """Show revenue, expenses, and net income for a selected period."""
    if current_user_role not in ("Admin", "Manager"):
        messagebox.showerror("Access Denied", "Only administrators or managers can access accounting.", parent=parent)
        return

    window = Toplevel(parent) if parent else tk.Tk()
    window.title("Accounting - Income Statement")
    window.geometry("720x570")

    conn = sqlite3.connect("users.db")
    conn.execute("CREATE TABLE IF NOT EXISTS accounting_expenses (expense_id INTEGER PRIMARY KEY AUTOINCREMENT, expense_date DATE NOT NULL, description TEXT NOT NULL, amount REAL NOT NULL, category TEXT NOT NULL DEFAULT 'Other Expense')")
    expense_columns = {row[1] for row in conn.execute("PRAGMA table_info(accounting_expenses)").fetchall()}
    if "category" not in expense_columns:
        conn.execute("ALTER TABLE accounting_expenses ADD COLUMN category TEXT NOT NULL DEFAULT 'Other Expense'")
    conn.commit()

    controls = tk.Frame(window)
    controls.pack(fill="x", padx=10, pady=8)
    tk.Label(controls, text="From (YYYY-MM-DD):").pack(side="left")
    start = tk.Entry(controls, width=12)
    start.insert(0, datetime.now().strftime("%Y-%m-01"))
    start.pack(side="left", padx=4)
    tk.Label(controls, text="To:").pack(side="left")
    end = tk.Entry(controls, width=12)
    end.insert(0, datetime.now().strftime("%Y-%m-%d"))
    end.pack(side="left", padx=4)

    report = scrolledtext.ScrolledText(window, width=76, height=20, state="disabled")
    report.pack(fill="both", expand=True, padx=10, pady=5)

    def generate():
        try:
            start_date = datetime.strptime(start.get().strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
            end_date = datetime.strptime(end.get().strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
            revenue = conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM sales WHERE date(COALESCE(sale_date, timestamp)) BETWEEN ? AND ?", (start_date, end_date)).fetchone()[0] or 0
            cost_of_goods = conn.execute("SELECT COALESCE(SUM(si.cost_of_goods_sold), 0) FROM sale_items si JOIN sales s ON s.sale_id=si.sale_id WHERE date(COALESCE(s.sale_date, s.timestamp)) BETWEEN ? AND ?", (start_date, end_date)).fetchone()[0] or 0
            cost_of_goods += conn.execute("SELECT COALESCE(SUM(amount), 0) FROM accounting_expenses WHERE expense_date BETWEEN ? AND ? AND category='Cost of Goods'", (start_date, end_date)).fetchone()[0] or 0
            other_expenses = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM accounting_expenses WHERE expense_date BETWEEN ? AND ? AND category='Other Expense'", (start_date, end_date)).fetchone()[0] or 0
            gross_profit = revenue - cost_of_goods
            net_income = gross_profit - other_expenses
            statement = ("INCOME STATEMENT\n" + "=" * 52 + "\n" + f"Period: {start_date} to {end_date}\n\n" + f"Revenue (Sales)............... {revenue:,.2f}\n" + f"Cost of Goods Sold............ {cost_of_goods:,.2f}\n" + "-" * 52 + "\n" + f"GROSS PROFIT.................. {gross_profit:,.2f}\n" + f"Other Expenses................ {other_expenses:,.2f}\n" + "-" * 52 + "\n" + f"NET INCOME.................... {net_income:,.2f}\n")
            report.config(state="normal")
            report.delete("1.0", tk.END)
            report.insert("1.0", statement)
            report.config(state="disabled")
        except ValueError:
            messagebox.showerror("Invalid Date", "Use dates in YYYY-MM-DD format.", parent=window)

    def build_income_statement_pdf(pdf_path):
        statement = report.get("1.0", "end-1c").strip()
        if not statement.startswith("INCOME STATEMENT"):
            messagebox.showwarning(
                "Income Statement Required",
                "Generate a valid income statement before exporting or printing.",
                parent=window,
            )
            return False
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError:
            messagebox.showerror(
                "PDF Export Unavailable",
                "Install ReportLab to export or print the income statement as PDF.",
                parent=window,
            )
            return False

        document = canvas.Canvas(pdf_path, pagesize=letter)
        page_width, page_height = letter
        y = page_height - 60
        document.setFont("Courier-Bold", 14)
        document.drawCentredString(page_width / 2, y, "INCOME STATEMENT")
        y -= 32
        document.setFont("Courier", 10)
        for line in statement.splitlines()[1:]:
            if y < 50:
                document.showPage()
                document.setFont("Courier", 10)
                y = page_height - 50
            document.drawString(55, y, line[:100])
            y -= 16
        document.save()
        return True

    def export_income_statement_pdf():
        pdf_path = filedialog.asksaveasfilename(
            parent=window,
            title="Export Income Statement as PDF",
            defaultextension=".pdf",
            initialfile="income_statement.pdf",
            filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
        )
        if not pdf_path:
            return
        try:
            if build_income_statement_pdf(pdf_path):
                messagebox.showinfo("PDF Exported", f"Income statement saved to:\n{pdf_path}", parent=window)
        except Exception as exc:
            messagebox.showerror("PDF Export Failed", str(exc), parent=window)

    def print_income_statement():
        try:
            with tempfile.NamedTemporaryFile(
                prefix="income_statement_", suffix=".pdf", delete=False
            ) as pdf_file:
                pdf_path = pdf_file.name
            if not build_income_statement_pdf(pdf_path):
                os.unlink(pdf_path)
                return
            if platform.system() == "Windows":
                os.startfile(pdf_path, "print")
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", pdf_path])
            else:
                subprocess.Popen(["xdg-open", pdf_path])
        except Exception as exc:
            messagebox.showerror("Print Failed", str(exc), parent=window)

    def add_expense():
        dialog = Toplevel(window)
        dialog.title("Add Expense")
        fields = []
        for label, default in (("Date", datetime.now().strftime("%Y-%m-%d")), ("Description", ""), ("Amount", "")):
            tk.Label(dialog, text=label).pack(pady=(6, 0))
            entry = tk.Entry(dialog, width=30)
            entry.insert(0, default)
            entry.pack()
            fields.append(entry)
        tk.Label(dialog, text="Expense Category").pack(pady=(6, 0))
        category = ttk.Combobox(dialog, values=("Cost of Goods", "Other Expense"), state="readonly", width=27)
        category.set("Other Expense")
        category.pack()

        def save():
            try:
                datetime.strptime(fields[0].get().strip(), "%Y-%m-%d")
                amount = float(fields[2].get())
                if not fields[1].get().strip() or amount < 0:
                    raise ValueError
                conn.execute("INSERT INTO accounting_expenses (expense_date, description, amount, category) VALUES (?, ?, ?, ?)", (fields[0].get().strip(), fields[1].get().strip(), amount, category.get()))
                conn.commit()
                dialog.destroy()
                generate()
            except ValueError:
                messagebox.showerror("Invalid Expense", "Enter a valid date, description, and amount.", parent=dialog)

        tk.Button(dialog, text="Save", command=save, bg="#4CAF50", fg="white").pack(pady=10)

    def edit_expense():
        """Allow an administrator or manager to edit an existing expense."""
        dialog = Toplevel(window)
        dialog.title("Edit Expense")
        dialog.geometry("650x320")

        expense_tree = ttk.Treeview(
            dialog,
            columns=("ID", "Date", "Description", "Amount", "Category"),
            show="headings",
            height=9,
        )
        for column in ("ID", "Date", "Description", "Amount", "Category"):
            expense_tree.heading(column, text=column)
        expense_tree.column("ID", width=45, anchor="center")
        expense_tree.column("Date", width=95)
        expense_tree.column("Description", width=210)
        expense_tree.column("Amount", width=90, anchor="e")
        expense_tree.column("Category", width=130)
        expense_tree.pack(fill="both", expand=True, padx=8, pady=8)

        for expense in conn.execute(
            "SELECT expense_id, expense_date, description, amount, category "
            "FROM accounting_expenses ORDER BY expense_date DESC, expense_id DESC"
        ).fetchall():
            expense_tree.insert("", tk.END, values=expense)

        def open_selected_expense():
            selected = expense_tree.selection()
            if not selected:
                messagebox.showwarning("Selection Required", "Select an expense to edit.", parent=dialog)
                return

            values = expense_tree.item(selected[0], "values")
            edit_dialog = Toplevel(dialog)
            edit_dialog.title(f"Edit Expense #{values[0]}")
            fields = []
            for label, value in (("Date", values[1]), ("Description", values[2]), ("Amount", values[3])):
                tk.Label(edit_dialog, text=label).pack(pady=(6, 0))
                entry = tk.Entry(edit_dialog, width=30)
                entry.insert(0, value)
                entry.pack()
                fields.append(entry)

            tk.Label(edit_dialog, text="Expense Category").pack(pady=(6, 0))
            category = ttk.Combobox(
                edit_dialog,
                values=("Cost of Goods", "Other Expense"),
                state="readonly",
                width=27,
            )
            category.set(values[4])
            category.pack()

            def save_changes():
                try:
                    date_value = datetime.strptime(fields[0].get().strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
                    amount = float(fields[2].get())
                    description = fields[1].get().strip()
                    if not description or amount < 0:
                        raise ValueError
                    conn.execute(
                        "UPDATE accounting_expenses SET expense_date=?, description=?, amount=?, category=? WHERE expense_id=?",
                        (date_value, description, amount, category.get(), values[0]),
                    )
                    conn.commit()
                    edit_dialog.destroy()
                    dialog.destroy()
                    generate()
                except ValueError:
                    messagebox.showerror("Invalid Expense", "Enter a valid date, description, and amount.", parent=edit_dialog)

            tk.Button(edit_dialog, text="Save Changes", command=save_changes, bg="#FF9800", fg="white").pack(pady=10)

        tk.Button(dialog, text="Edit Selected Expense", command=open_selected_expense, bg="#FF9800", fg="white").pack(pady=8)

    tk.Button(window, text="Generate Income Statement", command=generate, bg="#3F51B5", fg="white").pack(side="left", padx=10, pady=8)
    tk.Button(window, text="Export as PDF", command=export_income_statement_pdf, bg="#009688", fg="white").pack(side="left", padx=5, pady=8)
    tk.Button(window, text="Print", command=print_income_statement, bg="#607D8B", fg="white").pack(side="left", padx=5, pady=8)
    tk.Button(window, text="Add Expense", command=add_expense, bg="#FF9800", fg="white").pack(side="left", pady=8)
    tk.Button(window, text="Edit Expense", command=edit_expense, bg="#795548", fg="white").pack(side="left", padx=8, pady=8)
    window.protocol("WM_DELETE_WINDOW", lambda: (conn.close(), window.destroy()))
    generate()


# ==========================================
# Production DISPLAY MODULE
# ==========================================

def open_Production_display_window(parent=None, current_user_role="Staff"):
    """Display live sales items for Production prep and order tracking."""
    Production_win = Toplevel(parent) if parent else Toplevel()
    Production_win.title(f"Production Display - {current_user_role}")
    Production_win.geometry("880x620")
    Production_win.configure(bg="#1f1f1f")

    header = tk.Frame(Production_win, bg="#1f1f1f")
    header.pack(fill="x", padx=12, pady=(12, 8))
    tk.Label(
        header,
        text="🍽️ Production Display",
        font=("Arial", 16, "bold"),
        fg="#FFFFFF",
        bg="#1f1f1f",
    ).pack(side=tk.LEFT)

    status_var = tk.StringVar(value="Waiting")
    tk.Label(
        header,
        textvariable=status_var,
        font=("Arial", 10, "bold"),
        fg="#FFD54F",
        bg="#1f1f1f",
    ).pack(side=tk.RIGHT, padx=8)

    tree = ttk.Treeview(
        Production_win,
        columns=("Order #", "Time", "Item", "Qty", "Notes", "Status"),
        show="headings",
        height=18,
    )
    tree.heading("Order #", text="Order #")
    tree.heading("Time", text="Time")
    tree.heading("Item", text="Item")
    tree.heading("Qty", text="Qty")
    tree.heading("Notes", text="Notes")
    tree.heading("Status", text="Status")

    for col, width in {
        "Order #": 90,
        "Time": 120,
        "Item": 230,
        "Qty": 60,
        "Notes": 170,
        "Status": 110,
    }.items():
        tree.column(col, width=width, anchor="center")
    tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    tree.tag_configure("waiting", background="#2d2d2d", foreground="#fff")
    tree.tag_configure("ready", background="#E8F5E9", foreground="#1B5E20")
    tree.tag_configure("finished", background="#1B5E20", foreground="#fff")

    with sqlite3.connect("users.db") as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS production_order_status (
                sale_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

    def refresh_Production():
        for row in tree.get_children():
            tree.delete(row)

        conn = sqlite3.connect("users.db")
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='sale_items'"
            )
            if not cursor.fetchone():
                return

            cursor.execute(
                """
                SELECT s.sale_id, s.timestamp, si.item_name, si.quantity, ''
                FROM sales s
                JOIN sale_items si ON si.sale_id = s.sale_id
                ORDER BY s.timestamp DESC, s.sale_id DESC, si.item_name
                """
            )
            rows = cursor.fetchall()
            status_rows = cursor.execute(
                "SELECT sale_id, status FROM production_order_status"
            ).fetchall()
            order_status = {str(sale_id): status for sale_id, status in status_rows}
        finally:
            conn.close()

        if not rows:
            status_var.set("No active orders")
            return

        status_var.set(f"{len(rows)} item(s) queued")
        for sale_id, ts, item_name, quantity, notes in rows:
            status = order_status.get(str(sale_id), "Waiting")
            tag = "finished" if status == "Finished" else "waiting"
            tree.insert(
                "",
                tk.END,
                values=(sale_id, ts, item_name, quantity, notes or "-", status),
                tags=(tag,),
            )

    def mark_selected_status(status, success_message):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning(
                "Selection Required",
                f"Select an item in the production list before marking it as {status.lower()}.",
                parent=Production_win,
            )
            return

        sale_ids = {
            str(tree.item(item, "values")[0]).strip()
            for item in selected
            if tree.item(item, "values")
        }
        try:
            with sqlite3.connect("users.db") as conn:
                conn.executemany(
                    """INSERT INTO production_order_status (sale_id, status, updated_at)
                       VALUES (?, ?, CURRENT_TIMESTAMP)
                       ON CONFLICT(sale_id) DO UPDATE SET
                           status=excluded.status, updated_at=CURRENT_TIMESTAMP""",
                    ((sale_id, status) for sale_id in sale_ids),
                )
        except sqlite3.Error as error:
            messagebox.showerror(
                "Production Status", f"Unable to update the order status: {error}",
                parent=Production_win,
            )
            return
        refresh_Production()
        status_var.set(success_message)

    def mark_selected_preparing():
        mark_selected_status("Preparing", "Preparing — queue display updated")

    def mark_selected_finished():
        mark_selected_status("Finished", "Done preparing — queue display updated")

    button_bar = tk.Frame(Production_win, bg="#1f1f1f")
    button_bar.pack(fill="x", padx=10, pady=(0, 12))
    tk.Button(
        button_bar,
        text="🔄 Refresh",
        command=refresh_Production,
        bg="#2196F3",
        fg="white",
        width=12,
    ).pack(side=tk.LEFT, padx=5)
    tk.Button(
        button_bar,
        text="🍳 Preparing",
        command=mark_selected_preparing,
        bg="#FF9800",
        fg="white",
        width=12,
    ).pack(side=tk.LEFT, padx=5)
    tk.Button(
        button_bar,
        text="✅ Done Preparing",
        command=mark_selected_finished,
        bg="#4CAF50",
        fg="white",
        width=12,
    ).pack(side=tk.LEFT, padx=5)

    tree.bind("<<TreeviewSelect>>", lambda event: None)
    refresh_Production()


# ==========================================
# QUEUE DISPLAY MODULE
# ==========================================

def open_queue_display_window(parent=None, current_user_role="Staff"):
    """Open a queue display driven by the transaction number in the sales table."""
    queue_win = Toplevel(parent) if parent is not None else Toplevel()
    queue_win.title("Queue Display")
    queue_win.geometry("720x520")
    queue_win.minsize(560, 410)

    queue_win.configure(bg="#f6f9fc")

    header = tk.Frame(queue_win, bg="#1e293b", padx=16, pady=18)
    header.pack(fill="x")

    ready_var = tk.StringVar(value="--")
    preparing_var = tk.StringVar(value="--")
    serving_var = tk.StringVar(value="--")

    status_frame = tk.Frame(header, bg="#1e293b")
    status_frame.pack(fill="x")

    preparing_panel = tk.Frame(status_frame, bg="#334155", padx=10, pady=10)
    preparing_panel.pack(side=tk.LEFT, fill="both", expand=True, padx=(0, 5))
    tk.Label(
        preparing_panel,
        textvariable=preparing_var,
        fg="#fb923c",
        bg="#334155",
        font=("Arial", 100, "bold"),
    ).pack()
    tk.Label(
        preparing_panel,
        text="NOW PREPARING",
        fg="#f8fafc",
        bg="#334155",
        font=("Arial", 11, "bold"),
    ).pack(pady=(2, 0))

    ready_panel = tk.Frame(status_frame, bg="#334155", padx=10, pady=10)
    ready_panel.pack(side=tk.LEFT, fill="both", expand=True, padx=5)
    tk.Label(
        ready_panel,
        textvariable=ready_var,
        fg="#60a5fa",
        bg="#334155",
        font=("Arial", 100, "bold"),
    ).pack()
    tk.Label(
        ready_panel,
        text="READY FOR PICKUP",
        fg="#f8fafc",
        bg="#334155",
        font=("Arial", 11, "bold"),
    ).pack(pady=(2, 0))

    serving_panel = tk.Frame(status_frame, bg="#334155", padx=10, pady=10)
    serving_panel.pack(side=tk.LEFT, fill="both", expand=True, padx=(5, 0))
    tk.Label(
        serving_panel,
        textvariable=serving_var,
        fg="#fbbf24",
        bg="#334155",
        font=("Arial", 100, "bold"),
    ).pack()
    tk.Label(
        serving_panel,
        text="NOW SERVING",
        fg="#f8fafc",
        bg="#334155",
        font=("Arial", 11, "bold"),
    ).pack(pady=(2, 0))

    list_frame = tk.LabelFrame(queue_win, text="Queue List", padx=10, pady=8)
    list_frame.pack(fill="both", expand=True, padx=12, pady=(12, 8))

    queue_tree = ttk.Treeview(
        list_frame,
        columns=("Queue #", "Transaction #", "Table #", "Date & Time", "Cashier"),
        show="headings",
        height=12,
    )
    queue_tree.heading("Queue #", text="Queue #")
    queue_tree.heading("Transaction #", text="Transaction #")
    queue_tree.heading("Table #", text="Table Number")
    queue_tree.heading("Date & Time", text="Date & Time")
    queue_tree.heading("Cashier", text="Cashier")

    queue_tree.column("Queue #", width=80, anchor="center")
    queue_tree.column("Transaction #", width=220, anchor="center")
    queue_tree.column("Table #", width=120, anchor="center")
    queue_tree.column("Date & Time", width=180, anchor="center")
    queue_tree.column("Cashier", width=180, anchor="w")
    queue_tree.pack(fill="both", expand=True)

    buzzer_stop_event = threading.Event()
    buzzer_thread = {"thread": None}

    def stop_buzzer():
        """Stop any active buzzer sound currently playing for the selected customer."""
        buzzer_stop_event.set()
        try:
            if platform.system() == "Windows":
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def select_customer_from_queue(event=None):
        """When a queue row is selected, use that customer number for the buzzer."""
        selected = queue_tree.selection()
        if not selected:
            return
        values = queue_tree.item(selected[0], "values")
        if not values or len(values) < 2:
            return
        txn_number = str(values[1]).strip()
        if txn_number in {"-", "No transactions", ""}:
            return
        serving_var.set(txn_number)

    def refresh_queue():
        for row in queue_tree.get_children():
            queue_tree.delete(row)
        try:
            with sqlite3.connect("users.db") as connection:
                rows = connection.execute(
                    """
                    SELECT sale_id, timestamp, cashier_name, buzzer_number
                    FROM sales
                    ORDER BY sale_id DESC
                    LIMIT 15
                    """
                ).fetchall()
        except sqlite3.Error:
            rows = []

        if not rows:
            serving_var.set("No queue")
            queue_tree.insert("", tk.END, values=("-", "No transactions", "-", "-", "-"))
            return

        for position, (sale_id, timestamp, cashier_name, table_number) in enumerate(rows, start=1):
            queue_tree.insert(
                "",
                tk.END,
                values=(
                    position,
                    sale_id,
                    table_number or "-",
                    timestamp or "-",
                    cashier_name or "-",
                ),
            )

        selected_rows = queue_tree.get_children()
        if selected_rows:
            queue_tree.selection_set(selected_rows[0])
            select_customer_from_queue()
        else:
            serving_var.set(str(rows[0][0]))

    def refresh_ready_order():
        """Show the latest order marked done in the production display."""
        try:
            with sqlite3.connect("users.db") as connection:
                ready = connection.execute(
                    """SELECT sale_id FROM production_order_status
                       WHERE status='Finished' ORDER BY updated_at DESC, sale_id DESC LIMIT 1"""
                ).fetchone()
                preparing = connection.execute(
                    """SELECT sale_id FROM production_order_status
                       WHERE status='Preparing' ORDER BY updated_at DESC, sale_id DESC LIMIT 1"""
                ).fetchone()
            if ready:
                ready_var.set(str(ready[0]))
            if preparing:
                preparing_var.set(str(preparing[0]))
        except sqlite3.Error:
            pass
        if queue_win.winfo_exists():
            queue_win.after(1500, refresh_ready_order)

    def ring_customer_buzzer(number=None):
        """Ring the buzzer for the selected customer number or current serving value."""
        if number is None:
            selected = queue_tree.selection()
            if selected:
                values = queue_tree.item(selected[0], "values")
                if values and len(values) >= 2:
                    number = values[1]
            if number is None:
                number = serving_var.get()

        current_number = str(number).strip()
        if not current_number or current_number in {"--", "No queue"}:
            messagebox.showwarning("No Customer Selected", "There is no current customer number to ring.", parent=queue_win)
            return

        serving_var.set(current_number)
        stop_buzzer()
        buzzer_stop_event.clear()

        def beep_loop():
            try:
                if platform.system() == "Windows":
                    import winsound
                    while not buzzer_stop_event.is_set():
                        winsound.Beep(2200, 350)
                        if buzzer_stop_event.wait(0.20):
                            break
                        winsound.Beep(2500, 450)
                        if buzzer_stop_event.wait(0.25):
                            break
                else:
                    while not buzzer_stop_event.is_set():
                        queue_win.bell()
                        if buzzer_stop_event.wait(0.35):
                            break
                        queue_win.bell()
                        if buzzer_stop_event.wait(0.45):
                            break
            except Exception:
                while not buzzer_stop_event.is_set():
                    queue_win.bell()
                    if buzzer_stop_event.wait(0.5):
                        break

        buzzer_thread["thread"] = threading.Thread(target=beep_loop, daemon=True)
        buzzer_thread["thread"].start()

        messagebox.showinfo(
            "Customer Buzzer",
            f"Ringing buzzer for customer number: {current_number}",
            parent=queue_win,
        )

    def call_next_customer():
        try:
            with sqlite3.connect("users.db") as connection:
                next_row = connection.execute(
                    """
                    SELECT sale_id, timestamp, cashier_name, buzzer_number
                    FROM sales
                    ORDER BY sale_id ASC
                    LIMIT 1
                    """
                ).fetchone()
        except sqlite3.Error:
            next_row = None

        if next_row is None:
            serving_var.set("No queue")
            messagebox.showwarning("Queue Empty", "There are no transactions in the queue.", parent=queue_win)
            return

        sale_id, timestamp, cashier_name, table_number = next_row
        serving_var.set(str(sale_id))
        queue_tree.selection_remove(*queue_tree.selection())
        for row in queue_tree.get_children():
            values = queue_tree.item(row, "values")
            if values and len(values) >= 2 and str(values[1]) == str(sale_id):
                queue_tree.selection_set(row)
                break
        ring_customer_buzzer(sale_id)
        messagebox.showinfo(
            "Now Serving",
            f"Now Serving Customer Number: {sale_id}\nTable Number: {table_number or 'N/A'}\nCashier: {cashier_name or 'N/A'}",
            parent=queue_win,
        )

    def mark_selected_served():
        """Remove the selected transaction from the queue and order records."""
        selected = queue_tree.selection()
        if not selected:
            messagebox.showwarning(
                "No Queue Selected",
                "Select a transaction from the Queue List before marking it served.",
                parent=queue_win,
            )
            return

        values = queue_tree.item(selected[0], "values")
        if not values or len(values) < 2:
            return

        sale_id = str(values[1]).strip()
        if not sale_id or sale_id in {"-", "No transactions"}:
            messagebox.showwarning(
                "No Transaction Number",
                "The selected row does not have a transaction number.",
                parent=queue_win,
            )
            return

        if not messagebox.askyesno(
            "Mark as Served",
            f"Remove transaction {sale_id} from the order list?",
            parent=queue_win,
        ):
            return

        try:
            with sqlite3.connect("users.db") as connection:
                connection.execute("DELETE FROM production_order_status WHERE sale_id=?", (sale_id,))
                connection.execute("DELETE FROM sale_items WHERE sale_id=?", (sale_id,))
                connection.execute("DELETE FROM sales WHERE sale_id=?", (sale_id,))
                connection.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Mark as Served",
                f"Unable to remove the served order: {error}",
                parent=queue_win,
            )
            return

        stop_buzzer()
        if serving_var.get() == sale_id:
            serving_var.set("--")
        if preparing_var.get() == sale_id:
            preparing_var.set("--")
        if ready_var.get() == sale_id:
            ready_var.set("--")
        refresh_queue()

    def select_queue_for_preparing():
        """Set NOW PREPARING to the transaction number of the selected row."""
        selected = queue_tree.selection()
        if not selected:
            messagebox.showwarning(
                "No Queue Selected",
                "Select a transaction from the Queue List first.",
                parent=queue_win,
            )
            return

        values = queue_tree.item(selected[0], "values")
        if not values or len(values) < 2:
            return

        transaction_number = str(values[1]).strip()
        if not transaction_number or transaction_number in {"-", "No transactions"}:
            messagebox.showwarning(
                "No Transaction Number",
                "The selected row does not have a transaction number.",
                parent=queue_win,
            )
            return

        preparing_var.set(transaction_number)

    button_row = tk.Frame(queue_win, bg="#f6f9fc")
    button_row.pack(fill="x", padx=12, pady=(0, 12))
    tk.Button(
        button_row,
        text="📋 Select for Preparing",
        command=select_queue_for_preparing,
        bg="#3b82f6",
        fg="white",
        font=("Arial", 10, "bold"),
        width=18,
    ).pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(
        button_row,
        text="🔔 Call Next Customer",
        command=call_next_customer,
        bg="#16a34a",
        fg="white",
        font=("Arial", 10, "bold"),
        width=18,
    ).pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(
        button_row,
        text="🔔 Ring Selected Customer",
        command=lambda: ring_customer_buzzer(),
        bg="#f59e0b",
        fg="white",
        font=("Arial", 10, "bold"),
        width=18,
    ).pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(
        button_row,
        text="✅ Served",
        command=mark_selected_served,
        bg="#10b981",
        fg="white",
        font=("Arial", 10, "bold"),
        width=12,
    ).pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(
        button_row,
        text="� Stop Buzzer",
        command=stop_buzzer,
        bg="#ef4444",
        fg="white",
        font=("Arial", 10, "bold"),
        width=14,
    ).pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(
        button_row,
        text="🔄 Refresh Queue",
        command=refresh_queue,
        bg="#2563eb",
        fg="white",
        font=("Arial", 10, "bold"),
        width=16,
    ).pack(side=tk.LEFT)
    tk.Button(
        queue_win,
        text="Close",
        command=queue_win.destroy,
        width=12,
    ).pack(pady=(0, 12))

    queue_tree.bind("<<TreeviewSelect>>", select_customer_from_queue)
    refresh_queue()
    refresh_ready_order()
    return queue_win


# ==========================================
# BLUETOOTH BUZZER SETUP
# ==========================================
def open_bluetooth_buzzer_setup_window(parent=None):
    """Configure paired Bluetooth buzzers and assign customer numbers."""
    window = Toplevel(parent) if parent is not None else Toplevel()
    window.title("Bluetooth Buzzer Connection & Setup")
    window.geometry("680x500")
    window.minsize(560, 400)
    window.configure(bg="#f6f9fc")

    with sqlite3.connect("users.db") as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS bluetooth_buzzers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_name TEXT NOT NULL,
                customer_number TEXT NOT NULL UNIQUE,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

    tk.Label(window, text="Bluetooth Buzzer Setup", font=("Arial", 16, "bold"),
             bg="#f6f9fc", fg="#1e293b").pack(anchor="w", padx=16, pady=(14, 4))
    tk.Label(
        window,
        text="Pair the buzzer in Bluetooth settings, then select it and assign a customer number.",
        bg="#f6f9fc", fg="#475569", wraplength=630, justify="left",
    ).pack(anchor="w", padx=16, pady=(0, 12))

    form = tk.Frame(window, bg="#f6f9fc")
    form.pack(fill="x", padx=16)
    tk.Label(form, text="Paired Bluetooth device:", bg="#f6f9fc").grid(row=0, column=0, sticky="w", pady=5)
    device_var = tk.StringVar()
    device_picker = ttk.Combobox(form, textvariable=device_var, state="normal", width=42)
    device_picker.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
    tk.Label(form, text="Customer / queue number:", bg="#f6f9fc").grid(row=1, column=0, sticky="w", pady=5)
    number_var = tk.StringVar()
    tk.Entry(form, textvariable=number_var, width=45).grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
    form.grid_columnconfigure(1, weight=1)

    assignments = ttk.Treeview(window, columns=("device", "number"), show="headings", height=9)
    assignments.heading("device", text="Bluetooth Device")
    assignments.heading("number", text="Assigned Customer Number")
    assignments.column("device", width=360, anchor="w")
    assignments.column("number", width=220, anchor="center")
    assignments.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    def refresh_assignments():
        assignments.delete(*assignments.get_children())
        with sqlite3.connect("users.db") as connection:
            rows = connection.execute(
                "SELECT device_name, customer_number FROM bluetooth_buzzers ORDER BY customer_number"
            ).fetchall()
        for device_name, customer_number in rows:
            assignments.insert("", tk.END, values=(device_name, customer_number))

    def refresh_devices():
        if platform.system() != "Windows":
            messagebox.showinfo("Bluetooth Devices", "Enter the paired device name manually on this operating system.", parent=window)
            return
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | Where-Object {$_.Status -eq 'OK'} | Select-Object -ExpandProperty FriendlyName"],
                capture_output=True, text=True, timeout=12, check=False,
            )
            devices = sorted({line.strip() for line in result.stdout.splitlines() if line.strip()})
            device_picker["values"] = devices
            if devices and not device_var.get():
                device_var.set(devices[0])
            elif not devices:
                messagebox.showinfo("No Devices Found", "Pair the buzzer in Windows Bluetooth settings, then scan again.", parent=window)
        except (OSError, subprocess.SubprocessError) as error:
            messagebox.showerror("Device Scan Failed", f"Unable to scan Bluetooth devices:\n{error}", parent=window)

    def open_bluetooth_settings():
        try:
            if platform.system() == "Windows":
                os.startfile("ms-settings:bluetooth")
            else:
                messagebox.showinfo("Bluetooth Settings", "Open your system Bluetooth settings to pair the buzzer.", parent=window)
        except (AttributeError, OSError) as error:
            messagebox.showerror("Bluetooth Settings", f"Could not open Bluetooth settings:\n{error}", parent=window)

    def save_assignment():
        device_name = device_var.get().strip()
        customer_number = number_var.get().strip()
        if not device_name or not customer_number:
            messagebox.showwarning("Missing Information", "Enter a device name and customer number.", parent=window)
            return
        try:
            with sqlite3.connect("users.db") as connection:
                connection.execute(
                    "INSERT INTO bluetooth_buzzers (device_name, customer_number) VALUES (?, ?) "
                    "ON CONFLICT(customer_number) DO UPDATE SET device_name=excluded.device_name, updated_at=CURRENT_TIMESTAMP",
                    (device_name, customer_number),
                )
            refresh_assignments()
            messagebox.showinfo("Saved", f"{device_name} is assigned to customer number {customer_number}.", parent=window)
        except sqlite3.Error as error:
            messagebox.showerror("Save Failed", f"Unable to save assignment:\n{error}", parent=window)

    def select_assignment(event=None):
        selected = assignments.selection()
        if selected:
            device_name, customer_number = assignments.item(selected[0], "values")
            device_var.set(device_name)
            number_var.set(customer_number)

    actions = tk.Frame(window, bg="#f6f9fc")
    actions.pack(fill="x", padx=16, pady=10)
    tk.Button(actions, text="Scan Paired Devices", command=refresh_devices, bg="#2563eb", fg="white").pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(actions, text="Open Bluetooth Settings", command=open_bluetooth_settings, bg="#64748b", fg="white").pack(side=tk.LEFT, padx=(0, 8))
    tk.Button(actions, text="Save Assignment", command=save_assignment, bg="#16a34a", fg="white").pack(side=tk.LEFT)
    assignments.bind("<<TreeviewSelect>>", select_assignment)
    refresh_assignments()


# ==========================================
# AUTHENTICATION MODULE (LOGIN, SIGN UP, FORGOT PASS)
# ==========================================
class mainloop:
    """Concrete Tk event-loop wrapper with lifecycle helpers.

    This class provides the common methods a lightweight application shell
    expects: initialize, get/set, update, reset, close, and context-manager
    support while delegating the actual Tk loop to the wrapped root window.
    """

    def __init__(self, root=None, **kwargs):
        # Keep a supplied Tk-compatible object; otherwise create a fresh
        # application root.  This makes the wrapper usable both standalone
        # and when embedded in the existing application window.
        self.root = root if root is not None else tk.Tk()
        self.kwargs = dict(kwargs)
        self._closed = False
        if self.kwargs:
            self.root.configure(**self.kwargs)
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.close)
        except tk.TclError:
            pass

    def initialize(self, root=None, **kwargs):
        """Attach a root window and return this wrapper."""
        if root is not None:
            self.root = root
        if kwargs:
            self.root.configure(**kwargs)
        self._closed = False
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.close)
        except tk.TclError:
            pass
        return self

    def get(self, option=None):
        """Return a single option or a snapshot of the wrapped root state."""
        if option is not None:
            return self.root.cget(option)
        return {
            "title": self.root.title(),
            "geometry": self.root.geometry(),
            "state": self.root.state(),
        }

    def set(self, option=None, value=None, **options):
        """Configure the wrapped root and return this wrapper."""
        if option is not None:
            if not isinstance(option, str) or not option:
                raise ValueError("option must be a non-empty string")
            options[option] = value
        if options:
            self.root.configure(**options)
        return self

    def reset(self):
        """Destroy all child widgets while keeping the root window usable."""
        for widget in self.root.winfo_children():
            widget.destroy()
        return self

    def update(self, **kwargs):
        """Apply options and process queued events before returning."""
        if kwargs:
            self.root.configure(**kwargs)
        self.root.update_idletasks()
        self.root.update()
        return self

    def to_dict(self):
        """Return a serializable state dict for the wrapped root."""
        return self.get()

    def copy(self):
        """Create a fresh mainloop for a clone of the current root."""
        duplicate = self.__class__()
        duplicate.title(self.root.title())
        duplicate.geometry(self.root.geometry())
        return duplicate

    def title(self, value=None):
        """Get or set the window title."""
        if value is None:
            return self.root.title()
        self.root.title(value)
        return self

    def geometry(self, value=None):
        """Get or set the window geometry."""
        if value is None:
            return self.root.geometry()
        self.root.geometry(value)
        return self

    def close(self):
        """Quit the Tk loop and destroy the wrapped root safely."""
        if self._closed:
            return self
        self._closed = True
        try:
            self.root.quit()
        except tk.TclError:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        return self

    def start(self):
        """Start the Tk event loop."""
        if self.root.winfo_exists():
            self.root.mainloop()
        return self

    def stop(self):
        """Stop the event loop and return control to the caller."""
        try:
            self.root.quit()
        except tk.TclError:
            pass
        return self

    def __enter__(self):
        """Return the wrapper for context-manager usage."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Close the wrapped root when the context ends."""
        self.close()
        return False

    def __call__(self):
        """Invoke the wrapped Tk main loop."""
        return self.start()

    def __repr__(self):
        return f"mainloop(root={self.root!r}, closed={self._closed})"


class root(tk.Tk):
    """Concrete application root with the standard Tk lifecycle hooks."""

    def __init__(self, **kwargs):
        super().__init__()
        if kwargs:
            self.configure(**kwargs)
        self._closed = False
        self.protocol("WM_DELETE_WINDOW", self.close)

    def initialize(self):
        """Initialize the database and return this application root."""
        init_db()
        return self

    def get(self, option=None):
        """Return one window option or a snapshot of the root state."""
        if option is not None:
            return self.cget(option)
        return {
            "title": self.title(),
            "geometry": self.geometry(),
            "state": self.state(),
        }

    def set(self, option=None, value=None, **options):
        """Configure the root and return it for fluent lifecycle use."""
        if option is not None:
            if not isinstance(option, str) or not option:
                raise ValueError("option must be a non-empty string")
            options[option] = value
        if options:
            self.configure(**options)
        return self

    def reset(self):
        """Clear child widgets while keeping the root window usable."""
        for widget in self.winfo_children():
            widget.destroy()
        return self

    def update(self, **kwargs):
        """Apply window options and process pending Tk events."""
        if kwargs:
            self.configure(**kwargs)
        self.update_idletasks()
        super().update()
        return self

    def to_dict(self):
        """Return the root's useful serializable runtime state."""
        return self.get()

    def copy(self):
        """Create a fresh root with the same basic window configuration."""
        duplicate = self.__class__()
        duplicate.title(self.title())
        duplicate.geometry(self.geometry())
        return duplicate

    def __enter__(self):
        """Return the root for use as a context manager."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Close the root when leaving a context-manager scope."""
        self.close()
        return False

    def close(self):
        """Stop the event loop and destroy the root safely."""
        if not self._closed:
            self._closed = True
            self.quit()
            self.destroy()


class tree:
    """Concrete tree-like container with lifecycle helpers and dictionary semantics.

    This keeps the lightweight application model consistent with the other helper
    classes in this file while exposing a practical implementation for common
    methods that would otherwise be left as abstract stubs.
    """

    def __init__(self, root=None, data=None, **kwargs):
        self.root = root
        self.data = {}
        self.kwargs = dict(kwargs)
        if data is not None:
            self.data.update(data)

    @classmethod
    def from_dict(cls, data=None, root=None, **kwargs):
        """Create a tree from a mapping, preserving the current metadata."""
        return cls(root=root, data=dict(data or {}), **kwargs)

    def initialize(self, root=None, data=None, **kwargs):
        """Attach a root object and/or rehydrate the stored tree data."""
        if root is not None:
            self.root = root
        if data is not None:
            self.data = dict(data)
        if kwargs:
            self.kwargs.update(kwargs)
        return self

    def get(self, key=None, default=None):
        """Return a single entry or a copy of the entire stored tree."""
        if key is None:
            return dict(self.data)
        return self.data.get(key, default)

    def set(self, key, value=None, **kwargs):
        """Store one value and return this tree for chaining."""
        if not isinstance(key, str) or not key:
            raise ValueError("tree key must be a non-empty string")
        if value is not None or key not in self.data:
            self.data[key] = value
        if kwargs:
            self.data.update(kwargs)
        return self

    def reset(self):
        """Clear all stored values while keeping the object usable."""
        self.data.clear()
        self.kwargs.clear()
        self.root = None
        return self

    def update(self, data=None, **kwargs):
        """Merge in new mapping data and additional metadata."""
        if data is not None:
            if hasattr(data, "items"):
                self.data.update(data)
            else:
                for key, value in dict(data).items():
                    self.data[key] = value
        if kwargs:
            self.data.update(kwargs)
        return self

    def to_dict(self):
        """Serialize tree state into a plain dictionary."""
        return {"root": self.root, "data": dict(self.data), **self.kwargs}

    def serialize(self):
        """Compatibility alias that returns the same structure as ``to_dict``."""
        return self.to_dict()

    def copy(self):
        """Create a detached copy of the current tree."""
        duplicate = self.__class__(root=self.root, data=self.data, **self.kwargs)
        return duplicate

    def clone(self):
        """Alias for ``copy()`` for callers expecting a clone-style API."""
        return self.copy()

    def close(self):
        """Release stored values and detach the root reference."""
        return self.reset()

    def insert(self, key, value):
        """Store a key/value pair and return the inserted value."""
        self.data[key] = value
        return value

    def remove(self, key, default=None):
        """Delete and return a value, or the provided default when missing."""
        return self.data.pop(key, default)

    def delete(self, key, default=None):
        """Alias for remove() for compatibility with tree-like APIs."""
        return self.remove(key, default)

    def clear(self):
        """Drop every stored item from the tree."""
        self.data.clear()
        return self

    def keys(self):
        return self.data.keys()

    def iterkeys(self):
        """Return an iterator over the stored keys."""
        return iter(self.data.keys())

    def items(self):
        return self.data.items()

    def iteritems(self):
        """Return an iterator over ``(key, value)`` pairs."""
        return iter(self.data.items())

    def values(self):
        return self.data.values()

    def itervalues(self):
        """Return an iterator over stored values."""
        return iter(self.data.values())

    def append(self, key, value):
        """Add a key/value pair using a list-like alias."""
        return self.insert(key, value)

    def extend(self, items):
        """Insert multiple key/value pairs from a mapping or iterable."""
        if hasattr(items, "items"):
            self.data.update(items)
            return self
        for key, value in items:
            self.insert(key, value)
        return self

    def insert_many(self, *mappings, **kwargs):
        """Merge one or more mappings and keyword pairs into the stored data."""
        return self.update_many(*mappings, **kwargs)

    def pop(self, key, default=None):
        """Remove a key and return its value, or the supplied default."""
        return self.data.pop(key, default)

    def has(self, key):
        """Return whether the specified key exists in the tree."""
        return key in self.data

    def find(self, key, default=None):
        """Look up a value by key without raising if it is missing."""
        return self.data.get(key, default)

    def traverse(self, callback=None):
        """Depth-first walk the tree values, optionally processing them with a callback."""
        for key, value in self.data.items():
            if callback is not None:
                callback(key, value)
        return self

    def walk(self, callback=None):
        """Alias for traverse() to support tree-walk callers."""
        return self.traverse(callback=callback)

    def flatten(self):
        """Return the tree's stored values as a list, preserving insertion order."""
        return list(self.data.values())

    def replace(self, key, value, default=None):
        """Set a key to ``value`` and return the previous value when present."""
        old = self.data.get(key, default)
        self.data[key] = value
        return old

    def get_or_create(self, key, default=None):
        """Return the stored value and create it when the key is missing."""
        if key not in self.data:
            self.data[key] = default
        return self.data[key]

    def __contains__(self, key):
        return key in self.data

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
        return value

    def __delitem__(self, key):
        del self.data[key]

    def __iter__(self):
        return iter(self.data)

    def __len__(self):
        return len(self.data)

    def __bool__(self):
        return bool(self.data) or bool(self.kwargs) or self.root is not None

    def __eq__(self, other):
        if not isinstance(other, tree):
            return self.data == other
        return self.root == other.root and self.data == other.data and self.kwargs == other.kwargs

    def __ne__(self, other):
        return not self.__eq__(other)

    def __enter__(self):
        """Return this tree for use in a context manager."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Release stored data and detach the root when leaving a scope."""
        self.close()
        return False

    def setdefault(self, key, default=None):
        """Return the stored value for a key, creating it if missing."""
        if key not in self.data:
            self.data[key] = default
        return self.data[key]

    def getitem(self, key, default=None):
        """Compatibility alias for reading a value without raising when missing."""
        return self.data.get(key, default)

    def update_many(self, *mappings, **kwargs):
        """Merge one or more mappings into the current tree data."""
        for mapping in mappings:
            if mapping is None:
                continue
            if hasattr(mapping, "items"):
                self.data.update(mapping)
            else:
                self.data.update(dict(mapping))
        if kwargs:
            self.data.update(kwargs)
        return self

    def add(self, key, value):
        """Alias for insert() for tree-like container APIs."""
        return self.insert(key, value)

    def __repr__(self):
        return f"tree(root={self.root!r}, data={self.data!r})"


class SystemDataBackupWindow:
    """Main backup and restore window for all system users."""

    def __init__(self, parent=None):
        self.parent = parent
        self.window = Toplevel(parent) if parent is not None else Toplevel()
        self.window.title("System Data Backup")
        self.window.geometry("760x500")
        self.window.minsize(620, 420)
        self.window.configure(bg="#f3f6fb")

        title = tk.Label(
            self.window,
            text="System Data Backup & Restore",
            font=("Arial", 18, "bold"),
            fg="#0f172a",
            bg="#f3f6fb",
        )
        title.pack(pady=(18, 8))

        subtitle = tk.Label(
            self.window,
            text="This backup feature is available to all users. Export a backup, import from a prior backup, or open the backup folder.",
            font=("Arial", 10),
            fg="#475569",
            bg="#f3f6fb",
            wraplength=700,
            justify="center",
        )
        subtitle.pack(pady=(0, 18))

        button_frame = tk.Frame(self.window, bg="#f3f6fb")
        button_frame.pack(pady=8)

        tk.Button(
            button_frame,
            text="Export Backup",
            width=22,
            height=2,
            bg="#2563eb",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.export_backup,
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            button_frame,
            text="Import Backup",
            width=22,
            height=2,
            bg="#059669",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.import_backup,
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            button_frame,
            text="Open Backup Folder",
            width=22,
            height=2,
            bg="#7c3aed",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.open_backup_folder,
        ).pack(side=tk.LEFT, padx=10)

        status_frame = tk.LabelFrame(
            self.window,
            text="Backup Status",
            padx=12,
            pady=12,
            bg="#ffffff",
            fg="#0f172a",
            font=("Arial", 10, "bold"),
        )
        status_frame.pack(fill="both", expand=True, padx=18, pady=(18, 10))

        self.log_area = scrolledtext.ScrolledText(
            status_frame,
            height=15,
            wrap=tk.WORD,
            font=("Arial", 10),
            bg="#f8fafc",
            fg="#0f172a",
        )
        self.log_area.pack(fill="both", expand=True)
        self.log_area.insert(
            tk.END,
            "Backup system ready.\n"
            "- Export creates a backup ZIP file.\n"
            "- Import restores a previously exported backup.\n"
            "- This window is available to every user.\n",
        )
        self.log_area.configure(state="disabled")

        tk.Button(
            self.window,
            text="Close",
            width=16,
            command=self.window.destroy,
            bg="#e2e8f0",
            fg="#0f172a",
            font=("Arial", 10, "bold"),
        ).pack(pady=(0, 14))

    def _log(self, message):
        self.log_area.configure(state="normal")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_area.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state="disabled")

    def _backup_dir(self):
        folder = os.path.join(os.getcwd(), "system_backups")
        os.makedirs(folder, exist_ok=True)
        return folder

    def _database_files(self):
        candidates = [
            "users.db",
            "inventory.db",
            "sales.db",
            "stock.db",
            "settings.db",
            "database.db",
        ]
        return [name for name in candidates if os.path.exists(name)]

    def export_backup(self):
        try:
            backup_dir = self._backup_dir()
            default_name = f"system_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".zip",
                title="Save system backup",
                initialfile=default_name,
                initialdir=backup_dir,
            )
            if not file_path:
                self._log("Export cancelled by user.")
                return

            database_files = self._database_files()
            if not database_files:
                raise FileNotFoundError("No system database files were found to back up.")

            import zipfile

            with zipfile.ZipFile(file_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for db_file in database_files:
                    archive.write(db_file, arcname=os.path.basename(db_file))
                    self._log(f"Added {db_file} to backup archive.")

            self._log(f"Backup exported successfully to {file_path}.")
            _tk_messagebox.showinfo("Backup Export", "System backup exported successfully.")
        except Exception as exc:
            self._log(f"Export failed: {exc}")
            _tk_messagebox.showerror("Backup Export", f"Export failed: {exc}")

    def import_backup(self):
        try:
            import zipfile

            file_path = filedialog.askopenfilename(
                title="Select backup archive",
                initialdir=self._backup_dir(),
                filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")],
            )
            if not file_path:
                self._log("Import cancelled by user.")
                return

            with zipfile.ZipFile(file_path, "r") as archive:
                for member in archive.namelist():
                    if member.endswith("/"):
                        continue
                    target_name = os.path.basename(member)
                    if not target_name:
                        continue
                    target_path = os.path.join(os.getcwd(), target_name)
                    if os.path.exists(target_path):
                        os.remove(target_path)
                    with archive.open(member, "r") as source, open(target_path, "wb") as target:
                        target.write(source.read())
                    self._log(f"Restored {target_name} from backup.")

            self._log("Backup import completed successfully.")
            _tk_messagebox.showinfo("Backup Import", "System backup imported successfully.")
        except Exception as exc:
            self._log(f"Import failed: {exc}")
            _tk_messagebox.showerror("Backup Import", f"Import failed: {exc}")

    def open_backup_folder(self):
        folder = self._backup_dir()
        self._log(f"Opening backup folder: {folder}")
        try:
            if platform.system() == "Windows":
                os.startfile(folder)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as exc:
            self._log(f"Could not open backup folder: {exc}")
            _tk_messagebox.showerror("Open Backup Folder", f"Could not open backup folder: {exc}")


def open_system_data_backup_window(parent=None):
    """Open the system data backup and restore window for all users."""
    return SystemDataBackupWindow(parent=parent)


def open_store_details_window(parent=None, current_user_role="Admin"):
    """Open the store profile dialog used for receipt headers."""
    settings = get_store_settings()
    win = Toplevel(parent) if parent is not None else Toplevel()
    win.title("Store Details")
    win.geometry("420x320")
    win.resizable(False, False)

    tk.Label(win, text="Store Name:", font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(16, 2))
    store_name_var = tk.StringVar(value=settings["store_name"])
    tk.Entry(win, textvariable=store_name_var, width=42).pack(padx=18, fill="x")

    tk.Label(win, text="Address:", font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(10, 2))
    address_var = tk.StringVar(value=settings["address"])
    tk.Entry(win, textvariable=address_var, width=42).pack(padx=18, fill="x")

    tk.Label(win, text="TIN Number:", font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(10, 2))
    tin_var = tk.StringVar(value=settings.get("tin_number", ""))
    tk.Entry(win, textvariable=tin_var, width=42).pack(padx=18, fill="x")

    tk.Label(win, text="VAT / Non-VAT:", font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(10, 2))
    vat_var = tk.StringVar(value=settings["vat_status"])
    ttk.Combobox(win, textvariable=vat_var, values=["VAT", "NON-VAT"], state="readonly", width=38).pack(padx=18, fill="x")

    def save_details():
        try:
            save_store_settings(
                store_name_var.get(),
                address_var.get(),
                vat_var.get(),
                tin_number=tin_var.get(),
            )
            messagebox.showinfo("Saved", "Store details updated successfully.")
            win.destroy()
        except Exception as exc:
            messagebox.showerror("Save Failed", f"Unable to save store details:\n{exc}")

    tk.Button(win, text="Save Store Details", command=save_details, bg="#4CAF50", fg="white", width=20).pack(pady=(16, 8))
    return win


def record_audit_event(username, action, details=""):
    """Store a timestamped user or system activity in the local audit history."""
    try:
        with sqlite3.connect("users.db") as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS application_audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_time TEXT NOT NULL,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT ''
            )""")
            connection.execute(
                "INSERT INTO application_audit_events(event_time, username, action, details) VALUES (?, ?, ?, ?)",
                (datetime.now().astimezone().isoformat(timespec="seconds"),
                 str(username or "System"), str(action), str(details)),
            )
    except sqlite3.Error:
        # Do not interrupt normal application use if activity logging is unavailable.
        pass


def open_audit_log_window(parent=None):
    """Display user/system activity and receipt audit events with timestamps."""
    window = Toplevel(parent) if parent is not None else Toplevel()
    window.title("Audit Log")
    window.geometry("920x520")
    window.minsize(680, 360)

    toolbar = ttk.Frame(window, padding=8)
    toolbar.pack(fill="x")
    ttk.Label(toolbar, text="Search:").pack(side="left")
    search_var = tk.StringVar()
    ttk.Entry(toolbar, textvariable=search_var, width=36).pack(side="left", padx=6)
    tree = ttk.Treeview(window, columns=("time", "user", "action", "details"), show="headings")
    for column, title, width in (
        ("time", "Date & Time", 190), ("user", "User", 140),
        ("action", "Activity", 220), ("details", "Details", 340),
    ):
        tree.heading(column, text=title)
        tree.column(column, width=width, anchor="w")
    scrollbar = ttk.Scrollbar(window, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(0, 8))
    scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=(0, 8))

    def refresh(*_):
        tree.delete(*tree.get_children())
        try:
            with sqlite3.connect("users.db") as connection:
                connection.execute("""CREATE TABLE IF NOT EXISTS application_audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, event_time TEXT NOT NULL,
                    username TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL DEFAULT ''
                )""")
                events = connection.execute(
                    "SELECT event_time, username, action, details FROM application_audit_events"
                ).fetchall()
                receipt_log_exists = connection.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_logs'"
                ).fetchone()
                if receipt_log_exists:
                    events.extend(connection.execute(
                        "SELECT event_time, who, action, COALESCE(detail, '') FROM audit_logs"
                    ).fetchall())
        except sqlite3.Error as error:
            messagebox.showerror("Audit Log", f"Could not load activity history: {error}", parent=window)
            return
        query = search_var.get().strip().casefold()
        for event in sorted(events, key=lambda row: str(row[0]), reverse=True):
            if not query or query in " ".join(str(value or "") for value in event).casefold():
                tree.insert("", tk.END, values=event)

    search_var.trace_add("write", refresh)
    ttk.Button(toolbar, text="Refresh", command=refresh).pack(side="left", padx=4)
    refresh()
    return window


class AuthSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("FAL System ")
        self.root.geometry("800x960")
        self.root.minsize(640, 720)

        self.current_user = None
        self.current_role = None

        self.show_login_frame()

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login_frame(self):
        self.clear_screen()
        self.root.geometry("800x960")
        self.root.minsize(640, 720)

        tk.Label(self.root, text="System Login", font=("Arial", 28, "bold")).pack(pady=30)

        tk.Label(self.root, text="Username:", font=("Arial", 14)).pack(pady=(12, 4))
        ent_user = tk.Entry(self.root, width=38, font=("Arial", 14))
        ent_user.pack(pady=4)

        tk.Label(self.root, text="Password:", font=("Arial", 14)).pack(pady=(18, 4))
        password_row = tk.Frame(self.root)
        password_row.pack(pady=4)
        ent_pass = tk.Entry(password_row, width=30, show="*", font=("Arial", 14))
        ent_pass.pack(side=tk.LEFT)

        def toggle_password_visibility():
            visible = ent_pass.cget("show") == "*"
            ent_pass.configure(show="" if visible else "*")
            password_toggle.configure(text="🙈" if visible else "👁")

        password_toggle = tk.Button(
            password_row,
            text="👁",
            command=toggle_password_visibility,
            width=4,
            height=1,
            bd=0,
            cursor="hand2",
            font=("Arial", 12),
        )
        password_toggle.pack(side=tk.LEFT, padx=(8, 0))

        def perform_login():
            u = ent_user.get().strip()
            p = ent_pass.get()

            if not u or not p:
                messagebox.showerror("Error", "Please enter both username and password.")
                return

            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT username, role FROM users WHERE username=? AND password=?",
                (u, hash_password(p)),
            )
            account = cursor.fetchone()
            conn.close()

            if account:
                self.current_user = account[0]
                self.current_role = account[1]
                record_audit_event(self.current_user, "Login", f"Role: {self.current_role}")
                messagebox.showinfo("Welcome", f"Logged in successfully as {self.current_user} ({self.current_role})")
                self.show_dashboard()
            else:
                record_audit_event(u, "Failed login", "Invalid credentials")
                messagebox.showerror("Access Denied", "Invalid username or password.")

        tk.Button(
            self.root, text="🔐 Login", command=perform_login, bg="#4CAF50", fg="white", width=28, height=2, font=("Arial", 14, "bold")
        ).pack(pady=20)

        tk.Button(
            self.root, text="🔑 Forgot Password?", command=self.show_forgot_password_frame, fg="#2196F3", bd=0, font=("Arial", 12)
        ).pack(pady=6)

        tk.Button(
            self.root, text="📝 Sign Up New Account", command=self.show_signup_frame, fg="#9C27B0", bd=0, font=("Arial", 12)
        ).pack(pady=8)

    def show_signup_frame(self):
        self.clear_screen()
        self.root.geometry("800x960")
        self.root.minsize(640, 720)

        tk.Label(self.root, text="Register New Account", font=("Arial", 28, "bold")).pack(pady=30)

        tk.Label(self.root, text="Choose Username:", font=("Arial", 14)).pack(pady=(12, 4))
        ent_user = tk.Entry(self.root, width=38, font=("Arial", 14))
        ent_user.pack(pady=4)

        tk.Label(self.root, text="Choose Password:", font=("Arial", 14)).pack(pady=(18, 4))
        ent_pass = tk.Entry(self.root, width=38, show="*", font=("Arial", 14))
        ent_pass.pack(pady=4)

        tk.Label(self.root, text="Confirm Password:", font=("Arial", 14)).pack(pady=(18, 4))
        ent_confirm = tk.Entry(self.root, width=38, show="*", font=("Arial", 14))
        ent_confirm.pack(pady=4)

        def register_user():
            u = ent_user.get().strip()
            p = ent_pass.get()
            c = ent_confirm.get()

            if not u or not p:
                messagebox.showerror("Error", "All fields are required.")
                return
            if p != c:
                messagebox.showerror("Error", "Passwords do not match.")
                return

            conn = sqlite3.connect("users.db")
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    (u, hash_password(p), "Staff"),
                )
                conn.commit()
                record_audit_event(u, "Account created", "Self-registration")
                messagebox.showinfo("Success", f"Account created for '{u}'. You can now log in.")
                self.show_login_frame()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists. Choose a different username.")
            finally:
                conn.close()

        tk.Button(
            self.root, text="Create Account", command=register_user, bg="#9C27B0", fg="white", width=28, height=2, font=("Arial", 14, "bold")
        ).pack(pady=20)

        tk.Button(self.root, text="← Back to Login", command=self.show_login_frame, bd=0, font=("Arial", 12)).pack(pady=8)

    def show_forgot_password_frame(self):
        self.clear_screen()
        self.root.geometry("800x960")
        self.root.minsize(640, 720)

        tk.Label(self.root, text="Reset Password", font=("Arial", 28, "bold")).pack(pady=30)

        tk.Label(self.root, text="Enter Your Username:", font=("Arial", 14)).pack(pady=(12, 4))
        ent_user = tk.Entry(self.root, width=38, font=("Arial", 14))
        ent_user.pack(pady=4)

        tk.Label(self.root, text="Enter New Password:", font=("Arial", 14)).pack(pady=(18, 4))
        ent_new_pass = tk.Entry(self.root, width=38, show="*", font=("Arial", 14))
        ent_new_pass.pack(pady=4)

        def reset_password():
            u = ent_user.get().strip()
            p = ent_new_pass.get().strip()

            if not u or not p:
                messagebox.showerror("Error", "All fields are required.")
                return

            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("SELECT username FROM users WHERE username=?", (u,))
            if not cursor.fetchone():
                conn.close()
                messagebox.showerror("Error", "Username not found.")
                return

            cursor.execute("UPDATE users SET password=? WHERE username=?", (hash_password(p), u))
            conn.commit()
            conn.close()

            record_audit_event(u, "Password reset", "Password updated")
            messagebox.showinfo("Success", f"Password for '{u}' has been reset successfully.")
            self.show_login_frame()

        tk.Button(
            self.root, text="Update Password", command=reset_password, bg="#ff9800", fg="white", width=28, height=2, font=("Arial", 14, "bold")
        ).pack(pady=20)

        tk.Button(self.root, text="← Back to Login", command=self.show_login_frame, bd=0, font=("Arial", 12)).pack(pady=8)

    # ------------------------------------------
    # DASHBOARD DISPLAY WITH USER CONTROL PERMISSIONS
    # ------------------------------------------
    def show_dashboard(self):
        self.clear_screen()
        self.root.geometry("1180x660")
        self.root.minsize(930, 560)

        # Top User Banner
        banner = tk.Frame(self.root, bg="#333")
        banner.pack(fill="x")

        tk.Label(
            banner,
            text=f"User: {self.current_user} | Role: {self.current_role}",
            fg="white",
            bg="#333",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.LEFT, padx=10, pady=5)

        tk.Button(
            banner,
            text="🚪 Logout",
            command=lambda: (record_audit_event(self.current_user, "Logout"), self.show_login_frame()),
            bg="#f44336",
            fg="white",
            bd=0,
            padx=10,
        ).pack(side=tk.RIGHT, padx=5, pady=5)

        tk.Label(
            self.root, text="Main Application Control Panel", font=("Arial", 15, "bold")
        ).pack(pady=15)

        frame = tk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        for column in range(3):
            frame.grid_columnconfigure(column, weight=1)

        button_index = 0

        def place_button(widget):
            nonlocal button_index
            def log_button_activity(event):
                if event.widget is widget:
                    try:
                        label = str(widget.cget("text")).strip()
                    except tk.TclError:
                        label = "Button"
                    record_audit_event(self.current_user, "Button clicked", label)
            widget.bind("<Button-1>", log_button_activity, add="+")
            widget.grid(
                row=button_index // 3,
                column=button_index % 3,
                sticky="nsew",
                padx=10,
                pady=8,
                ipadx=6,
                ipady=6,
            )
            button_index += 1

        def open_scanner_setup():
            """Set preferences and test input from QR/barcode scanners."""
            setup = Toplevel(self.root)
            setup.title("QR Code & Barcode Scanner Setup")
            setup.geometry("480x370")
            setup.resizable(False, False)
            setup.transient(self.root)

            try:
                with sqlite3.connect("users.db") as connection:
                    connection.execute("""CREATE TABLE IF NOT EXISTS application_settings (
                        setting_key TEXT PRIMARY KEY,
                        setting_value TEXT NOT NULL
                    )""")
                    saved = dict(connection.execute(
                        "SELECT setting_key, setting_value FROM application_settings "
                        "WHERE setting_key IN ('scanner_device', 'scanner_suffix')"
                    ).fetchall())
            except sqlite3.Error:
                saved = {}

            body = ttk.Frame(setup, padding=16)
            body.pack(fill="both", expand=True)
            ttk.Label(body, text="Scanner device setup", font=("Arial", 14, "bold")).pack(anchor="w")
            ttk.Label(
                body,
                text="USB scanners usually act as keyboards: connect one, focus the test field, "
                     "then scan a code.",
                wraplength=440,
            ).pack(anchor="w", pady=(6, 12))

            ttk.Label(body, text="Device type").pack(anchor="w")
            device_var = tk.StringVar(value=saved.get("scanner_device", "USB barcode/QR scanner"))
            ttk.Combobox(
                body, textvariable=device_var,
                values=("USB barcode/QR scanner", "Camera QR scanner"),
                state="readonly",
            ).pack(fill="x", pady=(2, 10))

            ttk.Label(body, text="Scanner suffix").pack(anchor="w")
            suffix_var = tk.StringVar(value=saved.get("scanner_suffix", "Enter"))
            ttk.Combobox(
                body, textvariable=suffix_var,
                values=("Enter", "Tab", "None"), state="readonly",
            ).pack(fill="x", pady=(2, 10))

            ttk.Label(body, text="Test scan").pack(anchor="w")
            test_var = tk.StringVar()
            test_entry = ttk.Entry(body, textvariable=test_var)
            test_entry.pack(fill="x", pady=(2, 6))
            status_var = tk.StringVar(value="Ready to test scanner input.")
            ttk.Label(body, textvariable=status_var, wraplength=440).pack(anchor="w", pady=4)

            def check_camera():
                try:
                    import cv2
                except ImportError:
                    status_var.set("Camera QR scanning requires the optional opencv-python package.")
                    return
                camera = None
                try:
                    camera = cv2.VideoCapture(0)
                    status_var.set(
                        "Camera detected. Select Camera QR scanner to use it in the payment scanner."
                        if camera.isOpened() else "No camera detected; check its connection and permissions."
                    )
                except Exception as error:
                    status_var.set(f"Camera check failed: {error}")
                finally:
                    if camera is not None:
                        camera.release()

            def save_settings():
                try:
                    with sqlite3.connect("users.db") as connection:
                        connection.execute("""CREATE TABLE IF NOT EXISTS application_settings (
                            setting_key TEXT PRIMARY KEY,
                            setting_value TEXT NOT NULL
                        )""")
                        connection.executemany(
                            "INSERT OR REPLACE INTO application_settings(setting_key, setting_value) VALUES (?, ?)",
                            (("scanner_device", device_var.get()),
                             ("scanner_suffix", suffix_var.get())),
                        )
                except sqlite3.Error as error:
                    messagebox.showerror("Scanner Setup", f"Could not save settings: {error}", parent=setup)
                    return
                messagebox.showinfo("Scanner Setup", "Scanner preferences saved.", parent=setup)
                setup.destroy()

            test_entry.bind(
                "<KeyRelease>",
                lambda _event: status_var.set(
                    f"Scanner input received ({len(test_var.get())} characters)."
                    if test_var.get() else "Ready to test scanner input."
                ),
            )
            buttons = ttk.Frame(body)
            buttons.pack(fill="x", pady=(10, 0))
            ttk.Button(buttons, text="Check Camera", command=check_camera).pack(side="left")
            ttk.Button(buttons, text="Close", command=setup.destroy).pack(side="right")
            ttk.Button(buttons, text="Save", command=save_settings).pack(side="right", padx=6)
            test_entry.focus_set()

        btn_scanner_setup = tk.Button(
            frame,
            text="🔎 QR Code & Barcode Scanner Setup",
            font=("Arial", 11, "bold"),
            bg="#7C3AED",
            fg="white",
            width=28,
            height=2,
            command=open_scanner_setup,
        )
        place_button(btn_scanner_setup)

        btn_backup = tk.Button(
            frame,
            text="💾 System Data Backup",
            font=("Arial", 11, "bold"),
            bg="#0ea5e9",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_system_data_backup_window(self.root),
        )
        place_button(btn_backup)


        btn_store = tk.Button(
            frame,
            text="🏪 Store Details",
            font=("Arial", 11, "bold"),
            bg="#16a34a",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_store_details_window(self.root, current_user_role=self.current_role),
        )
        place_button(btn_store)

        btn_customers = tk.Button(
            frame,
            text="👥 Customer Records",
            font=("Arial", 11, "bold"),
            bg="#0891B2",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_customer_records_window(self.root),
        )
        place_button(btn_customers)

        # POS Button
        btn_pos = tk.Button(
            frame,
            text="🛒 Point of Sale (POS) & Catalog",
            font=("Arial", 11, "bold"),
            bg="#9C27B0",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_pos_window(
                self.root,
                current_user_role=self.current_role,
                current_user_name=self.current_user,
            ),
        )
        place_button(btn_pos)

        # Inventory Management Button
        btn_inventory = tk.Button(
            frame,
            text="📦 Inventory & Stock Manager",
            font=("Arial", 11, "bold"),
            bg="#009688",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_inventory_window(self.root, current_user_role=self.current_role),
        )
        place_button(btn_inventory)

        # User Manager Button (Admin only)
        btn_users = tk.Button(
            frame,
            text="👤 User Control Manager",
            font=("Arial", 11, "bold"),
            bg="#2196F3" if self.current_role == "Admin" else "#cccccc",
            fg="white" if self.current_role == "Admin" else "#666666",
            width=28,
            height=2,
            command=lambda: open_db_manager(self.root, current_user_role=self.current_role),
        )
        place_button(btn_users)

        btn_audit_log = tk.Button(
            frame,
            text="📋 Audit Log",
            font=("Arial", 11, "bold"),
            bg="#374151",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_audit_log_window(self.root),
        )
        place_button(btn_audit_log)

        # Supplier Management Button (Admin only)
        def open_suppliers_for_current_user():
            if self.current_role != "Admin":
                messagebox.showerror(
                    "Access Denied",
                    "Only administrators can manage suppliers.",
                )
                return

            open_supplier_window(
                self.root,
                current_user_role=self.current_role,
            )

        btn_suppliers = tk.Button(
            frame,
            text="🏢 Supplier Management",
            font=("Arial", 11, "bold"),
            bg="#4CAF50" if self.current_role == "Admin" else "#cccccc",
            fg="white" if self.current_role == "Admin" else "#666666",
            width=28,
            height=2,
            state=tk.NORMAL if self.current_role == "Admin" else tk.DISABLED,
            command=open_suppliers_for_current_user,
        )
        place_button(btn_suppliers)

        btn_procurement_payments = tk.Button(
            frame,
            text="💳 Procurement to Payment Records",
            font=("Arial", 11, "bold"),
            bg="#00897B",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_procurement_payment_window(self.root),
        )
        place_button(btn_procurement_payments)

       
        def open_delivery_details_for_current_user():
            if self.current_role != "Admin":
                messagebox.showerror(
                    "Access Denied",
                    "Only administrators can view delivery details.",
                    parent=self.root,
                )
                return
            try:
                open_supplier_window(
                    self.root,
                    current_user_role=self.current_role,
                    focus_tab="deliveries",
                )
            except Exception as error:
                messagebox.showerror(
                    "Delivery Details Error",
                    f"Unable to open delivery details:\n{error}",
                    parent=self.root,
                )

        btn_delivery_details = tk.Button(
            frame,
            text="🚚 Delivery Details",
            font=("Arial", 11, "bold"),
            bg="#FF9800" if self.current_role == "Admin" else "#cccccc",
            fg="white" if self.current_role == "Admin" else "#666666",
            width=28,
            height=2,
            state=tk.NORMAL if self.current_role == "Admin" else tk.DISABLED,
            command=open_delivery_details_for_current_user,
        )
        place_button(btn_delivery_details)

        btn_quote_tracking = tk.Button(
            frame,
            text="🧾 Quote to Delivery Tracking",
            font=("Arial", 11, "bold"),
            bg="#7B1FA2",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_quote_delivery_tracking_window(self.root),
        )
        place_button(btn_quote_tracking)

        def open_print_quotation():
            quotation_window = Toplevel(self.root)
            quotation_window.title("Create and Print Quotation")
            quotation_window.geometry("760x700")
            quotation_window.transient(self.root)

            store = get_store_settings()
            ttk.Label(
                quotation_window,
                text=store.get("store_name", "Store Name"),
                font=("Arial", 16, "bold"),
            ).pack(pady=(16, 2))
            store_address = store.get("address", "")
            store_info = " | ".join(
                value for value in (
                    store_address,
                    f"TIN: {store.get('tin_number', '')}" if store.get("tin_number") else "",
                    store.get("vat_status", ""),
                ) if value
            )
            ttk.Label(quotation_window, text=store_info, wraplength=560).pack(pady=(0, 12))

            form = ttk.Frame(quotation_window, padding=12)
            form.pack(fill="both", expand=True)
            ttk.Label(form, text="Customer name:").pack(anchor="w")
            customer_entry = ttk.Entry(form)
            customer_entry.pack(fill="x", pady=(2, 10))
            ttk.Label(form, text="Search existing inventory items:").pack(anchor="w")
            item_search_var = tk.StringVar()
            ttk.Entry(form, textvariable=item_search_var).pack(fill="x", pady=(2, 6))
            inventory_tree = ttk.Treeview(
                form, columns=("id", "name", "price", "unit"),
                show="headings", height=6,
            )
            for column, heading, width in (
                ("id", "ID", 55), ("name", "Item", 360),
                ("price", "Unit Price", 110), ("unit", "Unit", 90),
            ):
                inventory_tree.heading(column, text=heading)
                inventory_tree.column(column, width=width, anchor="w")
            inventory_tree.pack(fill="x", pady=(0, 4))

            try:
                with sqlite3.connect("users.db") as connection:
                    inventory_items = connection.execute(
                        "SELECT item_id, item_name, price, unit, barcode "
                        "FROM inventory ORDER BY item_name"
                    ).fetchall()
            except sqlite3.Error as error:
                inventory_items = []
                messagebox.showerror(
                    "Inventory Items", f"Unable to load inventory items:\n{error}",
                    parent=quotation_window,
                )

            def refresh_quotation_items(*_):
                query = item_search_var.get().strip().casefold()
                for row_id in inventory_tree.get_children():
                    inventory_tree.delete(row_id)
                for item_id, name, price, unit, barcode in inventory_items:
                    if query and not any(
                        query in str(value or "").casefold()
                        for value in (item_id, name, barcode)
                    ):
                        continue
                    inventory_tree.insert(
                        "", tk.END,
                        values=(item_id, name, f"₱{float(price or 0):.2f}", unit or "pcs"),
                    )

            def add_selected_quotation_item(event=None):
                selected = inventory_tree.selection()
                if not selected:
                    return
                _, name, displayed_price, unit = inventory_tree.item(
                    selected[0], "values"
                )
                line = f"{name} | Qty: 1 {unit} | Unit Price: {displayed_price}"
                current_details = details_text.get("1.0", "end-1c").strip()
                details_text.insert("end", ("\n" if current_details else "") + line)

            item_search_var.trace_add("write", refresh_quotation_items)
            inventory_tree.bind("<Double-1>", add_selected_quotation_item)
            ttk.Button(
                form, text="Add Selected Item to Quotation",
                command=add_selected_quotation_item,
            ).pack(anchor="e", pady=(0, 8))
            ttk.Label(form, text="Quotation details (items, quantities, prices):").pack(anchor="w")
            details_text = tk.Text(form, height=8, wrap="word")
            details_text.pack(fill="both", expand=True, pady=(2, 10))
            ttk.Label(form, text="Enter one item or line of quotation details per line.").pack(anchor="w")
            refresh_quotation_items()

            def print_quotation():
                customer = customer_entry.get().strip()
                details = details_text.get("1.0", "end-1c").strip()
                if not customer or not details:
                    messagebox.showerror(
                        "Print Quotation",
                        "Enter the customer name and quotation details.",
                        parent=quotation_window,
                    )
                    return
                item_width, quantity_width, price_width = 36, 14, 16
                table_width = item_width + quantity_width + price_width + 6
                table_lines = [
                    f"{'Item':<{item_width}} | {'Quantity':<{quantity_width}} | {'Unit Price':>{price_width}}",
                    "-" * table_width,
                ]
                for detail_line in details.splitlines():
                    item_name, quantity, unit_price = detail_line.strip(), "", ""
                    if " | Qty: " in detail_line and " | Unit Price: " in detail_line:
                        item_name, remainder = detail_line.split(" | Qty: ", 1)
                        quantity, unit_price = remainder.split(" | Unit Price: ", 1)
                    table_lines.append(
                        f"{item_name[:item_width]:<{item_width}} | "
                        f"{quantity[:quantity_width]:<{quantity_width}} | "
                        f"{unit_price[:price_width]:>{price_width}}"
                    )
                table_details = "\n".join(table_lines)
                quotation = "\n".join((
                    store.get("store_name", "Store Name"),
                    store_address,
                    store_info,
                    "=" * 60,
                    "QUOTATION",
                    f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    f"Customer: {customer}",
                    table_details,
                    "=" * 60,
                    "Thank you for your inquiry.",
                ))
                try:
                    import tempfile
                    with tempfile.NamedTemporaryFile(
                        mode="w", encoding="utf-8", suffix=".txt", delete=False
                    ) as quotation_file:
                        quotation_file.write(quotation)
                        quotation_path = quotation_file.name
                    if platform.system() != "Windows" or not hasattr(os, "startfile"):
                        raise OSError("Quotation printing is currently supported on Windows.")
                    os.startfile(quotation_path, "print")
                    messagebox.showinfo(
                        "Print Quotation",
                        "The quotation was sent to the default printer.",
                        parent=quotation_window,
                    )
                except Exception as error:
                    messagebox.showerror(
                        "Print Quotation",
                        f"Unable to print quotation:\n{error}",
                        parent=quotation_window,
                    )

            def search_for_devices():
                """Show available serial ports, printers, and scanner devices."""
                results = ["Barcode scanners (serial ports):"]
                try:
                    from serial.tools import list_ports
                    ports = list(list_ports.comports())
                    results.extend(
                        f"{port.device} — {port.description}" for port in ports
                    )
                    if not ports:
                        results.append("No serial ports found.")
                except ImportError:
                    results.append("pyserial is unavailable; checking Windows devices instead.")
                except Exception as error:
                    results.append(f"Could not search serial ports: {error}")

                results.append("\nPrinters:")
                printers = []
                printer_errors = []
                if platform.system() == "Windows":
                    try:
                        import win32print

                        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
                        records = win32print.EnumPrinters(flags, None, 2)
                        for record in records:
                            name = record.get("pPrinterName") or "Unknown printer"
                            status = int(record.get("Status") or 0)
                            attributes = int(record.get("Attributes") or 0)
                            problem_mask = 0x2 | 0x8 | 0x10 | 0x20 | 0x40 | 0x80 | 0x800 | 0x1000
                            if status & 0x80 or attributes & 0x400:
                                availability = "Offline"
                            elif status & problem_mask:
                                availability = "Needs attention"
                            else:
                                availability = "Available"
                            printers.append(f"{name} — {availability}")
                    except Exception as error:
                        printer_errors.append(f"Windows printer API: {error}")

                    if not printers:
                        try:
                            import subprocess

                            printer_query = (
                                "Get-CimInstance Win32_Printer | ForEach-Object { "
                                "$state = if ($_.WorkOffline -or $_.PrinterStatus -eq 7) "
                                "{ 'Offline' } elseif ($_.PrinterStatus -in @(2, 5, 6, 8, 9, 11)) "
                                "{ 'Needs attention' } else { 'Available' }; "
                                "'{0}`t{1}' -f $_.Name, $state }"
                            )
                            output = subprocess.run(
                                ["powershell", "-NoProfile", "-NonInteractive", "-Command", printer_query],
                                capture_output=True, text=True, timeout=15, check=True,
                            ).stdout
                            for line in output.splitlines():
                                if "\t" in line:
                                    name, state = line.split("\t", 1)
                                    if name.strip():
                                        printers.append(f"{name.strip()} — {state.strip()}")
                        except Exception as error:
                            printer_errors.append(f"Windows device query: {error}")
                else:
                    try:
                        import subprocess

                        output = subprocess.run(
                            ["lpstat", "-p"], capture_output=True, text=True,
                            timeout=15, check=True,
                        ).stdout
                        for line in output.splitlines():
                            parts = line.split()
                            if len(parts) < 3 or parts[0] != "printer":
                                continue
                            state_text = " ".join(parts[2:]).casefold()
                            availability = "Available" if "enabled" in state_text else "Offline/disabled"
                            printers.append(f"{parts[1]} — {availability}")
                    except Exception as error:
                        printer_errors.append(f"Printer service query: {error}")

                if printers:
                    results.extend(printers)
                elif printer_errors:
                    results.append("No printer queues detected. " + "; ".join(printer_errors))
                else:
                    results.append("No installed printers found.")

                results.append("\nInstalled printer/scanner devices:")
                try:
                    import subprocess

                    device_query = (
                        "Get-PnpDevice | Where-Object { "
                        "$_.Class -in @('Printer','Ports') -or "
                        "$_.FriendlyName -match 'printer|scanner|barcode' "
                        "} | Select-Object -ExpandProperty FriendlyName -Unique"
                    )
                    output = subprocess.run(
                        ["powershell", "-NoProfile", "-NonInteractive", "-Command", device_query],
                        capture_output=True,
                        text=True,
                        timeout=15,
                        check=True,
                    ).stdout
                    devices = [line.strip() for line in output.splitlines() if line.strip()]
                    results.extend(devices or ["No matching installed devices found."])
                except Exception as error:
                    results.append(f"Could not search installed devices: {error}")

                messagebox.showinfo(
                    "Search for Devices", "\n".join(results), parent=quotation_window
                )

            ttk.Button(
                quotation_window,
                text="🔍 Search for Barcode Scanners and Printers",
                command=search_for_devices,
            ).pack(pady=(0, 8))
            ttk.Button(
                quotation_window,
                text="🖨 Create and Print Quotation",
                command=print_quotation,
            ).pack(pady=(0, 14))

        btn_print_quotation = tk.Button(
            frame,
            text="🧾 Create & Print Quotation",
            font=("Arial", 11, "bold"),
            bg="#2563EB",
            fg="white",
            width=28,
            height=2,
            command=open_print_quotation,
        )
        place_button(btn_print_quotation)

        # Sales Reports Button
        sales_report_roles = {"admin", "manager", "staff"}

        def open_sales_reports_for_current_user():
            """Open the sales report for the authenticated dashboard user."""
            role = (self.current_role or "").strip()
            if role.casefold() not in sales_report_roles:
                messagebox.showerror(
                    "Access Denied",
                    "Your account is not authorized to view sales reports.",
                    parent=self.root,
                )
                return

            try:
                initialize_sales_db()
                open_sales_report_window(
                    parent=self.root,
                    current_user_role=role,
                )
            except (sqlite3.Error, OSError, tk.TclError) as error:
                messagebox.showerror(
                    "Sales Reports Error",
                    f"Unable to open sales reports:\n{error}",
                    parent=self.root,
                )
            except Exception as error:
                messagebox.showerror(
                    "Sales Reports Error",
                    f"Unexpected error while opening sales reports:\n{error}",
                    parent=self.root,
                )

        btn_sales_reports = tk.Button(
            frame,
            text="📊 Sales Reports",
            font=("Arial", 11, "bold"),
            bg="#607D8B",
            fg="white",
            width=28,
            height=2,
            state=(
                tk.NORMAL
                if (self.current_role or "").strip().casefold() in sales_report_roles
                else tk.DISABLED
            ),
            command=open_sales_reports_for_current_user,
        )
        place_button(btn_sales_reports)

        sales_analytics_roles = {"admin", "manager", "staff"}

        def open_sales_analytics_for_current_user():
            """Open the graph-based sales and salability dashboard."""
            role = (self.current_role or "").strip()
            if role.casefold() not in sales_analytics_roles:
                messagebox.showerror(
                    "Access Denied",
                    "Your account is not authorized to view sales analytics.",
                    parent=self.root,
                )
                return

            try:
                initialize_sales_db()
                open_sales_analytics_window(parent=self.root)
            except (sqlite3.Error, OSError, tk.TclError) as error:
                messagebox.showerror(
                    "Analytics Error",
                    f"Unable to open analytics dashboard:\n{error}",
                    parent=self.root,
                )
            except Exception as error:
                messagebox.showerror(
                    "Analytics Error",
                    f"Unexpected error while opening analytics dashboard:\n{error}",
                    parent=self.root,
                )

        btn_data_analytics = tk.Button(
            frame,
            text="📈 Data Analytics Dashboard",
            font=("Arial", 11, "bold"),
            bg="#0097A7",
            fg="white",
            width=28,
            height=2,
            state=(
                tk.NORMAL
                if (self.current_role or "").strip().casefold() in sales_analytics_roles
                else tk.DISABLED
            ),
            command=open_sales_analytics_for_current_user,
        )
        place_button(btn_data_analytics)

        btn_Production = tk.Button(
            frame,
            text="🍽️ Production Display",
            font=("Arial", 11, "bold"),
            bg="#32592E",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_Production_display_window(
                self.root,
                current_user_role=self.current_role,
            ),
        )
        place_button(btn_Production)

        btn_queue_display = tk.Button(
            frame,
            text="📞 Queue Display",
            font=("Arial", 11, "bold"),
            bg="#0f766e",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_queue_display_window(
                self.root,
                current_user_role=self.current_role,
            ),
        )
        place_button(btn_queue_display)

        btn_bluetooth_buzzer = tk.Button(
            frame,
            text="🔵 Bluetooth Buzzer Connection & Setup",
            font=("Arial", 11, "bold"),
            bg="#0284c7",
            fg="white",
            width=28,
            height=2,
            command=lambda: open_bluetooth_buzzer_setup_window(self.root),
        )
        place_button(btn_bluetooth_buzzer)

        # Accounting Button (Admin and Manager only)
        accounting_allowed = (self.current_role or "").strip().casefold() in {
            "admin",
            "manager",
        }

        def open_accounting_for_current_user():
            """Open accounting for the signed-in user with a safe error boundary."""
            role = (self.current_role or "").strip()
            if role.casefold() not in {"admin", "manager"}:
                messagebox.showerror(
                    "Access Denied",
                    "Only administrators or managers can access accounting.",
                    parent=self.root,
                )
                return

            try:
                initialize_sales_db()
                open_accounting_window(
                    parent=self.root,
                    current_user_role=role,
                )
            except (sqlite3.Error, OSError, tk.TclError) as error:
                messagebox.showerror(
                    "Accounting Error",
                    f"Unable to open accounting:\n{error}",
                    parent=self.root,
                )
            except Exception as error:
                messagebox.showerror(
                    "Accounting Error",
                    f"Unexpected error while opening accounting:\n{error}",
                    parent=self.root,
                )

        btn_accounting = Button(
            frame,
            text="💰 Accounting - Income Statement",
            font=("Arial", 11, "bold"),
            bg="#3F51B5" if accounting_allowed else "#cccccc",
            fg="white" if accounting_allowed else "#666666",
            width=28,
            height=2,
            state=tk.NORMAL if accounting_allowed else tk.DISABLED,
            command=open_accounting_for_current_user,
        )
        place_button(btn_accounting)

        attendance_allowed = (self.current_role or "").strip().casefold() == "admin"

        def open_attendance_for_current_user():
            role = (self.current_role or "").strip().casefold()
            if role != "admin":
                messagebox.showerror(
                    "Access Denied",
                    "Only administrators can access staff attendance and payroll.",
                    parent=self.root,
                )
                return
            open_attendance_window(self.root, self.current_user, role)

        btn_attendance = tk.Button(
            frame,
            text="🕒 Staff Attendance & Payroll",
            font=("Arial", 11, "bold"),
            bg="#795548" if attendance_allowed else "#cccccc",
            fg="white" if attendance_allowed else "#666666",
            width=28,
            height=2,
            state=tk.NORMAL if attendance_allowed else tk.DISABLED,
            command=open_attendance_for_current_user,
        )
        place_button(btn_attendance)

       

# ==========================================
# QUOTE TO DELIVERY TRACKING
# ==========================================
def open_quote_delivery_tracking_window(parent=None):
    """Create and manage quote records through delivery completion."""
    database = "users.db"
    statuses = (
        "Quoted", "Approved", "In Production", "Ready for Delivery",
        "Out for Delivery", "Delivered", "Cancelled",
    )
    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS quote_delivery_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote_number TEXT NOT NULL UNIQUE,
                customer_name TEXT NOT NULL,
                contact TEXT NOT NULL DEFAULT '',
                quote_date TEXT NOT NULL,
                delivery_date TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Quoted',
                amount REAL NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

    window = Toplevel(parent) if parent else Toplevel()
    window.title("Quote to Delivery Tracking")
    window.geometry("1050x650")
    window.minsize(850, 520)

    form = ttk.LabelFrame(window, text="Quote / Delivery Record", padding=10)
    form.pack(fill="x", padx=12, pady=10)
    fields = (
        ("Quote Number", 0, 0), ("Customer", 0, 2),
        ("Contact", 1, 0), ("Quote Date (YYYY-MM-DD)", 1, 2),
        ("Delivery Date (YYYY-MM-DD)", 2, 0), ("Amount", 2, 2),
    )
    entries = {}
    for label, row, column in fields:
        ttk.Label(form, text=label + ":").grid(row=row, column=column, sticky="w", padx=5, pady=4)
        entry = ttk.Entry(form, width=30)
        entry.grid(row=row, column=column + 1, sticky="ew", padx=5, pady=4)
        entries[label] = entry
    entries["Quote Date (YYYY-MM-DD)"].insert(0, datetime.now().strftime("%Y-%m-%d"))

    ttk.Label(form, text="Status:").grid(row=3, column=0, sticky="w", padx=5, pady=4)
    status_var = tk.StringVar(value="Quoted")
    ttk.Combobox(form, textvariable=status_var, values=statuses, state="readonly", width=27).grid(
        row=3, column=1, sticky="ew", padx=5, pady=4
    )
    ttk.Label(form, text="Notes:").grid(row=3, column=2, sticky="w", padx=5, pady=4)
    notes_entry = ttk.Entry(form, width=30)
    notes_entry.grid(row=3, column=3, sticky="ew", padx=5, pady=4)
    for column in (1, 3):
        form.grid_columnconfigure(column, weight=1)

    tree_frame = ttk.Frame(window)
    tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))
    columns = ("Quote", "Customer", "Contact", "Quote Date", "Delivery Date", "Status", "Amount", "Notes")
    tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
    widths = (120, 160, 115, 105, 120, 135, 95, 190)
    for column, width in zip(columns, widths):
        tree.heading(column, text=column)
        tree.column(column, width=width, minwidth=70, anchor="w")
    scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def refresh_records():
        tree.delete(*tree.get_children())
        with sqlite3.connect(database) as connection:
            records = connection.execute(
                "SELECT id, quote_number, customer_name, contact, quote_date, delivery_date, "
                "status, amount, notes FROM quote_delivery_records "
                "ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        for record in records:
            record_id, quote, customer, contact, quote_date, delivery_date, status, amount, notes = record
            tree.insert("", tk.END, iid=str(record_id), values=(
                quote, customer, contact, quote_date, delivery_date, status,
                f"₱{float(amount or 0):,.2f}", notes,
            ))

    def clear_form():
        for entry in entries.values():
            entry.delete(0, tk.END)
        entries["Quote Date (YYYY-MM-DD)"].insert(0, datetime.now().strftime("%Y-%m-%d"))
        status_var.set("Quoted")
        notes_entry.delete(0, tk.END)
        tree.selection_remove(tree.selection())

    def load_selected(_event=None):
        selected = tree.selection()
        if not selected:
            return
        values = tree.item(selected[0], "values")
        for label, value in zip(
            ("Quote Number", "Customer", "Contact", "Quote Date (YYYY-MM-DD)", "Delivery Date (YYYY-MM-DD)"),
            values[:5],
        ):
            entries[label].delete(0, tk.END)
            entries[label].insert(0, value)
        status_var.set(values[5])
        entries["Amount"].delete(0, tk.END)
        entries["Amount"].insert(0, str(values[6]).replace("₱", "").replace(",", "").strip())
        notes_entry.delete(0, tk.END)
        notes_entry.insert(0, values[7])

    def save_record():
        quote = entries["Quote Number"].get().strip()
        customer = entries["Customer"].get().strip()
        contact = entries["Contact"].get().strip()
        quote_date = entries["Quote Date (YYYY-MM-DD)"].get().strip()
        delivery_date = entries["Delivery Date (YYYY-MM-DD)"].get().strip()
        try:
            if not quote or not customer:
                raise ValueError("Quote number and customer are required.")
            datetime.strptime(quote_date, "%Y-%m-%d")
            if delivery_date:
                datetime.strptime(delivery_date, "%Y-%m-%d")
            amount = float(entries["Amount"].get().strip() or 0)
            if amount < 0:
                raise ValueError("Amount cannot be negative.")
        except ValueError as error:
            messagebox.showerror("Invalid Record", str(error) or "Enter dates as YYYY-MM-DD and a valid amount.", parent=window)
            return
        selected = tree.selection()
        try:
            with sqlite3.connect(database) as connection:
                if selected:
                    connection.execute(
                        "UPDATE quote_delivery_records SET quote_number=?, customer_name=?, contact=?, "
                        "quote_date=?, delivery_date=?, status=?, amount=?, notes=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (quote, customer, contact, quote_date, delivery_date, status_var.get(), amount,
                         notes_entry.get().strip(), int(selected[0])),
                    )
                else:
                    connection.execute(
                        "INSERT INTO quote_delivery_records "
                        "(quote_number, customer_name, contact, quote_date, delivery_date, status, amount, notes) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (quote, customer, contact, quote_date, delivery_date, status_var.get(), amount,
                         notes_entry.get().strip()),
                    )
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Quote", "That quote number is already recorded.", parent=window)
            return
        except sqlite3.Error as error:
            messagebox.showerror("Save Error", f"Could not save this record: {error}", parent=window)
            return
        refresh_records()
        clear_form()

    def delete_record():
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select a record to delete.", parent=window)
            return
        if not messagebox.askyesno("Confirm Delete", "Delete the selected tracking record?", parent=window):
            return
        with sqlite3.connect(database) as connection:
            connection.execute("DELETE FROM quote_delivery_records WHERE id=?", (int(selected[0]),))
        refresh_records()
        clear_form()

    tree.bind("<<TreeviewSelect>>", load_selected)
    buttons = ttk.Frame(window)
    buttons.pack(fill="x", padx=12, pady=(0, 12))
    ttk.Button(buttons, text="New / Clear", command=clear_form).pack(side="left")
    ttk.Button(buttons, text="Save Record", command=save_record).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete Selected", command=delete_record).pack(side="left")
    ttk.Button(buttons, text="Refresh", command=refresh_records).pack(side="right")
    refresh_records()
    return window


def open_procurement_payment_window(parent=None):
    """Create and manage procurement and supplier payment records."""
    database = "users.db"
    statuses = ("Pending", "Partially Paid", "Paid", "Cancelled")
    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS procurement_payment_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                purchase_order TEXT NOT NULL UNIQUE,
                supplier TEXT NOT NULL,
                procurement_date TEXT NOT NULL,
                payment_date TEXT NOT NULL DEFAULT '',
                amount REAL NOT NULL DEFAULT 0,
                payment_status TEXT NOT NULL DEFAULT 'Pending',
                payment_method TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

    window = Toplevel(parent) if parent else Toplevel()
    window.title("Procurement to Payment Records")
    window.geometry("1050x620")
    window.minsize(850, 500)

    form = ttk.LabelFrame(window, text="Procurement / Payment Record", padding=10)
    form.pack(fill="x", padx=12, pady=10)
    fields = (
        ("Purchase Order", 0, 0), ("Supplier", 0, 2),
        ("Procurement Date (YYYY-MM-DD)", 1, 0), ("Payment Date (YYYY-MM-DD)", 1, 2),
        ("Amount", 2, 0), ("Payment Method", 2, 2),
    )
    entries = {}
    for label, row, column in fields:
        ttk.Label(form, text=label + ":").grid(row=row, column=column, sticky="w", padx=5, pady=4)
        entry = ttk.Entry(form, width=30)
        entry.grid(row=row, column=column + 1, sticky="ew", padx=5, pady=4)
        entries[label] = entry
    entries["Procurement Date (YYYY-MM-DD)"].insert(0, datetime.now().strftime("%Y-%m-%d"))

    ttk.Label(form, text="Payment Status:").grid(row=3, column=0, sticky="w", padx=5, pady=4)
    status_var = tk.StringVar(value="Pending")
    ttk.Combobox(form, textvariable=status_var, values=statuses, state="readonly", width=27).grid(
        row=3, column=1, sticky="ew", padx=5, pady=4
    )
    ttk.Label(form, text="Notes:").grid(row=3, column=2, sticky="w", padx=5, pady=4)
    notes_entry = ttk.Entry(form, width=30)
    notes_entry.grid(row=3, column=3, sticky="ew", padx=5, pady=4)
    for column in (1, 3):
        form.grid_columnconfigure(column, weight=1)

    tree_frame = ttk.Frame(window)
    tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))
    columns = ("Purchase Order", "Supplier", "Procurement Date", "Payment Date", "Amount", "Status", "Method", "Notes")
    tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
    widths = (125, 160, 140, 130, 100, 125, 120, 190)
    for column, width in zip(columns, widths):
        tree.heading(column, text=column)
        tree.column(column, width=width, minwidth=70, anchor="w")
    scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def refresh_records():
        tree.delete(*tree.get_children())
        with sqlite3.connect(database) as connection:
            records = connection.execute(
                "SELECT id, purchase_order, supplier, procurement_date, payment_date, amount, "
                "payment_status, payment_method, notes FROM procurement_payment_records "
                "ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        for record_id, order, supplier, procurement_date, payment_date, amount, status, method, notes in records:
            tree.insert("", tk.END, iid=str(record_id), values=(
                order, supplier, procurement_date, payment_date,
                f"₱{float(amount or 0):,.2f}", status, method, notes,
            ))

    def clear_form():
        for entry in entries.values():
            entry.delete(0, tk.END)
        entries["Procurement Date (YYYY-MM-DD)"].insert(0, datetime.now().strftime("%Y-%m-%d"))
        status_var.set("Pending")
        notes_entry.delete(0, tk.END)
        tree.selection_remove(tree.selection())

    def load_selected(_event=None):
        selected = tree.selection()
        if not selected:
            return
        values = tree.item(selected[0], "values")
        for label, value in zip(
            ("Purchase Order", "Supplier", "Procurement Date (YYYY-MM-DD)", "Payment Date (YYYY-MM-DD)"),
            values[:4],
        ):
            entries[label].delete(0, tk.END)
            entries[label].insert(0, value)
        entries["Amount"].delete(0, tk.END)
        entries["Amount"].insert(0, str(values[4]).replace("₱", "").replace(",", "").strip())
        status_var.set(values[5])
        entries["Payment Method"].delete(0, tk.END)
        entries["Payment Method"].insert(0, values[6])
        notes_entry.delete(0, tk.END)
        notes_entry.insert(0, values[7])

    def save_record():
        order = entries["Purchase Order"].get().strip()
        supplier = entries["Supplier"].get().strip()
        procurement_date = entries["Procurement Date (YYYY-MM-DD)"].get().strip()
        payment_date = entries["Payment Date (YYYY-MM-DD)"].get().strip()
        try:
            if not order or not supplier:
                raise ValueError("Purchase order and supplier are required.")
            datetime.strptime(procurement_date, "%Y-%m-%d")
            if payment_date:
                datetime.strptime(payment_date, "%Y-%m-%d")
            amount = float(entries["Amount"].get().strip() or 0)
            if amount < 0:
                raise ValueError("Amount cannot be negative.")
        except ValueError as error:
            messagebox.showerror(
                "Invalid Record", str(error) or "Enter dates as YYYY-MM-DD and a valid amount.", parent=window
            )
            return
        selected = tree.selection()
        try:
            with sqlite3.connect(database) as connection:
                if selected:
                    connection.execute(
                        "UPDATE procurement_payment_records SET purchase_order=?, supplier=?, procurement_date=?, "
                        "payment_date=?, amount=?, payment_status=?, payment_method=?, notes=?, "
                        "updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (order, supplier, procurement_date, payment_date, amount, status_var.get(),
                         entries["Payment Method"].get().strip(), notes_entry.get().strip(), int(selected[0])),
                    )
                else:
                    connection.execute(
                        "INSERT INTO procurement_payment_records "
                        "(purchase_order, supplier, procurement_date, payment_date, amount, payment_status, payment_method, notes) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (order, supplier, procurement_date, payment_date, amount, status_var.get(),
                         entries["Payment Method"].get().strip(), notes_entry.get().strip()),
                    )
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Order", "That purchase order is already recorded.", parent=window)
            return
        except sqlite3.Error as error:
            messagebox.showerror("Save Error", f"Could not save this record: {error}", parent=window)
            return
        refresh_records()
        clear_form()

    def delete_record():
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select a record to delete.", parent=window)
            return
        if not messagebox.askyesno("Confirm Delete", "Delete the selected procurement/payment record?", parent=window):
            return
        with sqlite3.connect(database) as connection:
            connection.execute("DELETE FROM procurement_payment_records WHERE id=?", (int(selected[0]),))
        refresh_records()
        clear_form()

    tree.bind("<<TreeviewSelect>>", load_selected)
    buttons = ttk.Frame(window)
    buttons.pack(fill="x", padx=12, pady=(0, 12))
    ttk.Button(buttons, text="New / Clear", command=clear_form).pack(side="left")
    ttk.Button(buttons, text="Save Record", command=save_record).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete Selected", command=delete_record).pack(side="left")
    ttk.Button(buttons, text="Refresh", command=refresh_records).pack(side="right")
    refresh_records()
    return window


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================
class missing_employee_ids:
    """Migration helper for assigning stable employee identifiers."""

    def __init__(self, connection, prefix="EMP"):
        if connection is None or not hasattr(connection, "execute"):
            raise TypeError("connection must provide an execute method")
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("prefix must be a non-empty string")
        self.connection = connection
        self.prefix = prefix

    def find(self):
        """Return row IDs for users that do not yet have an employee ID."""
        return self.connection.execute(
            """SELECT rowid FROM users
               WHERE employee_id IS NULL OR TRIM(employee_id) = ''
               ORDER BY rowid"""
        ).fetchall()

    def assign(self, rowid):
        """Assign and return the deterministic ID for one user row."""
        try:
            rowid = int(rowid)
        except (TypeError, ValueError) as exc:
            raise ValueError("rowid must be an integer") from exc
        if rowid < 1:
            raise ValueError("rowid must be positive")

        employee_id = f"{self.prefix}{rowid:05d}"
        cursor = self.connection.execute(
            """UPDATE users SET employee_id=?
               WHERE rowid=? AND (employee_id IS NULL OR TRIM(employee_id) = '')""",
            (employee_id, rowid),
        )
        if cursor.rowcount == 0:
            row = self.connection.execute(
                "SELECT employee_id FROM users WHERE rowid=?", (rowid,)
            ).fetchone()
            if row is None:
                raise KeyError(f"user row {rowid} does not exist")
            return row[0]
        return employee_id

    def assign_all(self):
        """Populate all missing IDs and return ``(rowid, employee_id)`` pairs."""
        return [(rowid, self.assign(rowid)) for (rowid,) in self.find()]

    def __iter__(self):
        """Iterate over the users that still need migration."""
        return iter(self.find())


def initialize_attendance_db():
    """Create the attendance ledger used for time reports and payroll."""
    with sqlite3.connect("users.db") as connection:
        # Keep a stable employee identifier in the users table.  Existing
        # databases are upgraded here as well as newly created databases.
        user_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(users)")
        }
        if "employee_id" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN employee_id TEXT")
        missing_employee_ids(connection).assign_all()

        connection.execute("""
            CREATE TABLE IF NOT EXISTS staff_rates (
                username TEXT PRIMARY KEY,
                hourly_rate REAL NOT NULL DEFAULT 0,
                daily_rate REAL NOT NULL DEFAULT 0
            )
        """)
        connection.execute("""CREATE TABLE IF NOT EXISTS staff_attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            work_date TEXT NOT NULL,
            clock_in TEXT NOT NULL,
            clock_out TEXT,
            hourly_rate REAL NOT NULL DEFAULT 0,
            UNIQUE(username, work_date, clock_in)
        )""")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS staff_deductions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                deduction_type TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 0,
                amount REAL NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(username, deduction_type)
            )
        """)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_attendance_date ON staff_attendance(work_date, username)")


def get_staff_deductions(username):
    """Return the configured payroll deductions for one staff member."""
    if not username:
        return {}

    def normalize_label(label):
        text = (label or "").strip()
        if not text:
            return "Other"
        lowered = text.casefold()
        if lowered in {"witholding tax", "withholding tax"}:
            return "Withholding Tax"
        if lowered in {"others", "other", "other deductions", "other deduction"}:
            return "Other"
        return text

    with sqlite3.connect("users.db") as connection:
        rows = connection.execute(
            """
            SELECT deduction_type, enabled, amount, notes
            FROM staff_deductions
            WHERE username = ?
            ORDER BY deduction_type COLLATE NOCASE
            """,
            (username,),
        ).fetchall()

    if not rows:
        defaults = [
            ("PhilHealth", 0, 0.0, ""), ("SSS", 0, 0.0, ""), ("Pag-IBIG", 0, 0.0, ""), ("Withholding Tax", 0, 0.0, ""),
            ("Other", 0, 0.0, ""),
        ]
        with sqlite3.connect("users.db") as connection:
            for deduction_type, enabled, amount, notes in defaults:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO staff_deductions (username, deduction_type, enabled, amount, notes)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (username, deduction_type, enabled, amount, notes),
                )
            rows = connection.execute(
                """
                SELECT deduction_type, enabled, amount, notes
                FROM staff_deductions
                WHERE username = ?
                ORDER BY deduction_type COLLATE NOCASE
                """,
                (username,),
            ).fetchall()

    normalized = {}
    for deduction_type, enabled, amount, notes in rows:
        label = normalize_label(deduction_type)
        if label not in normalized:
            normalized[label] = {
                "enabled": bool(enabled),
                "amount": float(amount or 0.0),
                "notes": notes or "",
            }
        else:
            existing = normalized[label]
            existing["enabled"] = existing["enabled"] or bool(enabled)
            existing["amount"] = float(existing["amount"]) + float(amount or 0.0)
            existing["notes"] = (existing["notes"] + "; " + (notes or "")).strip("; ")

    return normalized


def open_attendance_window(parent, username, role):
    """Record clock events and generate date-range hours/payroll reports."""
    if (role or "").strip().casefold() != "admin":
        messagebox.showerror(
            "Access Denied",
            "Only administrators can access staff attendance and payroll.",
            parent=parent,
        )
        return

    initialize_attendance_db()
    window = Toplevel(parent)
    window.title("Staff Attendance & Payroll")
    window.geometry("1100x760")
    window.minsize(900, 620)
    window.update_idletasks()
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    window.geometry(
        f"1100x760+{max(0, (screen_width - 1100) // 2)}+"
        f"{max(0, (screen_height - 760) // 2)}"
    )
    ttk.Label(window, text=f"Signed in: {username}", font=("Arial", 11, "bold")).pack(pady=8)

    # Staff management: show every employee and allow administrators to edit
   # both hourly and daily rates without changing historical attendance.
    staff_frame = ttk.LabelFrame(window, text="All Employees - Pay Rates")
    staff_frame.pack(fill="both", expand=True, padx=12, pady=5)
    with sqlite3.connect("users.db") as connection:
        user_columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        if "employee_id" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN employee_id TEXT")
        missing_employee_ids(connection).assign_all()

    staff_tree = ttk.Treeview(
        staff_frame,
        columns=("Employee ID", "Employee", "Role", "Duty Status", "Clock In", "Hourly Rate", "Daily Rate"),
        show="headings",
        height=7,
    )
    for column, width in (("Employee ID", 100), ("Employee", 155), ("Role", 95), ("Duty Status", 100), ("Clock In", 165), ("Hourly Rate", 125), ("Daily Rate", 125)):
        staff_tree.heading(column, text=column)
        staff_tree.column(column, width=width, anchor="center")
    staff_tree.pack(side="left", fill="both", expand=True)
    staff_scroll = ttk.Scrollbar(staff_frame, orient="vertical", command=staff_tree.yview)
    staff_scroll.pack(side="right", fill="y")
    staff_tree.configure(yscrollcommand=staff_scroll.set)

    def refresh_staff_rates():
        staff_tree.delete(*staff_tree.get_children())
        with sqlite3.connect("users.db") as connection:
            rows = connection.execute("""
                SELECT u.employee_id, u.username, u.role,
                       COALESCE(r.hourly_rate, 0), COALESCE(r.daily_rate, 0),
                       (SELECT a.clock_in FROM staff_attendance AS a
                        WHERE a.username=u.username AND a.clock_out IS NULL
                        ORDER BY a.id DESC LIMIT 1)
                FROM users AS u
                LEFT JOIN staff_rates AS r ON r.username = u.username
                ORDER BY u.username COLLATE NOCASE
            """).fetchall()
        for employee_id, employee, employee_role, hourly, daily, clock_in in rows:
            staff_tree.insert("", tk.END, values=(
                employee_id, employee, employee_role or "Staff",
                "On Duty" if clock_in else "Off Duty", clock_in or "-",
                f"₱{hourly:,.2f}", f"₱{daily:,.2f}"
            ))

    def edit_staff_rates():
        selected = staff_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select an employee first.", parent=window)
            return
        values = staff_tree.item(selected[0], "values")
        editor = Toplevel(window)
        editor.title(f"Edit Rates - {values[1]}")
        editor.geometry("300x240")
        ttk.Label(editor, text=f"Employee: {values[1]}", font=("Arial", 10, "bold")).pack(pady=8)
        
        entries = {}
        # Fixed indices: values[3] is Hourly Rate, values[4] is Daily Rate
        for label, current in (("Hourly rate", values[5]), ("Daily rate", values[6])):
            ttk.Label(editor, text=label).pack()
            entry = ttk.Entry(editor, width=20)
            entry.insert(0, current.replace("₱", "").replace(",", "").strip())
            entry.pack(pady=3)
            entries[label] = entry

        def save_staff_rates():
            try:
                hourly = float(entries["Hourly rate"].get().strip())
                daily = float(entries["Daily rate"].get().strip())
                if hourly < 0 or daily < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid Rate", "Enter non-negative numeric rates.", parent=editor)
                return

            with sqlite3.connect("users.db") as connection:
                connection.execute("""
                    INSERT INTO staff_rates(username, hourly_rate, daily_rate)
                    VALUES (?, ?, ?)
                    ON CONFLICT(username) DO UPDATE SET
                        hourly_rate=excluded.hourly_rate,
                        daily_rate=excluded.daily_rate
                """, (values[1], hourly, daily))
            refresh_staff_rates()
            editor.destroy()

        ttk.Button(editor, text="Save Rates", command=save_staff_rates).pack(pady=12)

    ttk.Button(window, text="Edit Selected Employee Rate", command=edit_staff_rates).pack(pady=5)
    refresh_staff_rates() # Attendance log search: filter records by employee ID or staff name and
    # display the recorded clock-in/clock-out times without changing payroll.
    log_frame = ttk.LabelFrame(window, text="Search Staff Attendance Log")
    log_frame.pack(fill="both", expand=True, padx=12, pady=5)
    log_controls = ttk.Frame(log_frame)
    log_controls.pack(fill="x", padx=6, pady=5)
    ttk.Label(log_controls, text="Staff name or Employee ID:").pack(side="left")
    log_search_var = tk.StringVar()
    log_search_entry = ttk.Entry(log_controls, textvariable=log_search_var, width=28)
    log_search_entry.pack(side="left", padx=5)

    log_tree = ttk.Treeview(
        log_frame,
        columns=("Employee ID", "Staff", "Work Date", "Clock In", "Clock Out"),
        show="headings",
        height=5,
    )
    for column, width in (("Employee ID", 110), ("Staff", 180), ("Work Date", 110), ("Clock In", 180), ("Clock Out", 180)):
        log_tree.heading(column, text=column)
        log_tree.column(column, width=width, anchor="center")
    log_tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def refresh_attendance_log(*_):
        """Reload the attendance tree using the current staff-name filter."""
        log_tree.delete(*log_tree.get_children())
        search = (log_search_var.get() or "").strip()
        # Escape LIKE metacharacters so the search box performs a literal,
        # case-insensitive substring search.
        escaped_search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        try:
            with sqlite3.connect("users.db") as connection:
                rows = connection.execute(
                          """SELECT COALESCE(u.employee_id, ''), a.username,
                                        a.work_date, a.clock_in, a.clock_out
                              FROM staff_attendance AS a
                              LEFT JOIN users AS u ON u.username = a.username
                              WHERE (COALESCE(a.username, '') LIKE ? COLLATE NOCASE ESCAPE '\\'
                                        OR COALESCE(u.employee_id, '') LIKE ? COLLATE NOCASE ESCAPE '\\')
                              ORDER BY a.work_date DESC, a.clock_in DESC, a.username COLLATE NOCASE""",
                          (f"%{escaped_search}%", f"%{escaped_search}%"),
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Attendance log",
                f"Could not load attendance records: {error}",
                parent=window,
            )
            return []

        def format_timestamp(value):
            if not value:
                return "-"
            if isinstance(value, datetime):
                return value.isoformat(sep=" ", timespec="seconds")

            text = str(value).strip()
            if not text:
                return "-"
            # Normalize ISO timestamps while preserving unrecognized legacy values.
            if "T" in text:
                try:
                    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
                    return parsed.isoformat(sep=" ", timespec="seconds")
                except ValueError:
                    return text.replace("T", " ", 1)
            return text

        for employee_id, staff, work_date, clock_in_value, clock_out_value in rows:
            log_tree.insert(
                "",
                tk.END,
                values=(
                    employee_id or "-",
                    staff or "Unknown",
                    work_date or "-",
                    format_timestamp(clock_in_value),
                    format_timestamp(clock_out_value) if clock_out_value else "OPEN",
                ),
            )
        if not rows:
            log_tree.insert(
                "",
                tk.END,
                values=("No matching attendance records", "", "", "", ""),
                tags=("empty",),
            )
        return rows

    log_tree.tag_configure("empty", foreground="gray")

    log_search_var.trace_add("write", refresh_attendance_log)

    controls = ttk.Frame(window)
    controls.pack(fill="x", padx=12, pady=5)
    staff_id_var = tk.StringVar()
    selected_staff = {"username": None}

    deduction_panel = ttk.LabelFrame(window, text="Regulatory Deductions Checklist")
    deduction_panel.pack(fill="x", padx=12, pady=(0, 6))
    deduction_inputs = {}

    def refresh_deductions_panel():
        for child in deduction_panel.winfo_children():
            child.destroy()

        if not selected_staff["username"]:
            tk.Label(deduction_panel, text="Select an employee to manage statutory deductions.", fg="#666666").pack(padx=12, pady=10)
            return

        deductions = get_staff_deductions(selected_staff["username"])
        deduction_inputs.clear()
        for label, data in deductions.items():
            row = tk.Frame(deduction_panel)
            row.pack(fill="x", padx=8, pady=4)
            enabled_var = tk.BooleanVar(value=bool(data.get("enabled")))
            amount_var = tk.StringVar(value=f"{float(data.get('amount', 0.0)):.2f}")
            notes_var = tk.StringVar(value=str(data.get("notes", "")))
            tk.Checkbutton(row, text=label, variable=enabled_var).pack(side="left")
            tk.Label(row, text="Amount:").pack(side="left", padx=(12, 4))
            tk.Entry(row, textvariable=amount_var, width=12).pack(side="left")
            tk.Label(row, text="Notes:").pack(side="left", padx=(12, 4))
            tk.Entry(row, textvariable=notes_var, width=22).pack(side="left")
            deduction_inputs[label] = {
                "enabled": enabled_var,
                "amount": amount_var,
                "notes": notes_var,
            }
        tk.Button(deduction_panel, text="Save Deductions", command=save_deductions, width=18).pack(pady=(8, 10))

    def save_deductions():
        username = selected_staff["username"]
        if not username:
            messagebox.showwarning("Selection Required", "Select an employee first.", parent=window)
            return
        try:
            with sqlite3.connect("users.db") as connection:
                for deduction_name, config in deduction_inputs.items():
                    amount_value = config["amount"].get().strip()
                    amount = float(amount_value) if amount_value else 0.0
                    if amount < 0:
                        raise ValueError
                    connection.execute(
                        """
                        INSERT INTO staff_deductions (username, deduction_type, enabled, amount, notes)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(username, deduction_type) DO UPDATE SET
                            enabled = excluded.enabled,
                            amount = excluded.amount,
                            notes = excluded.notes,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (username, deduction_name, 1 if config["enabled"].get() else 0, amount, config["notes"].get().strip()),
                    )
            messagebox.showinfo("Saved", "Payroll deductions updated.", parent=window)
        except ValueError:
            messagebox.showerror("Invalid Amount", "Deduction amounts must be numeric and non-negative.", parent=window)

    ttk.Label(controls, text="Search Employee ID:").pack(side="left")
    ttk.Entry(controls, textvariable=staff_id_var, width=16).pack(side="left", padx=5)

    def search_staff_id():
        staff_id = staff_id_var.get().strip()
        if not staff_id:
            messagebox.showwarning("ID Required", "Enter a staff ID number.", parent=window)
            return
        try:
            with sqlite3.connect("users.db") as connection:
                employee = connection.execute(
                    "SELECT username, employee_id FROM users WHERE employee_id = ? COLLATE NOCASE",
                    (staff_id,),
                ).fetchone()
        except sqlite3.Error as error:
            messagebox.showerror("Staff Search", f"Could not search staff: {error}", parent=window)
            return
        if not employee:
            selected_staff["username"] = None
            messagebox.showerror("Staff Not Found", "No staff member has that ID number.", parent=window)
            refresh_deductions_panel()
            return
        selected_staff["username"] = employee[0]
        refresh_deductions_panel()
        messagebox.showinfo("Staff Found", f"Selected staff: {employee[0]} ({employee[1]})", parent=window)

    ttk.Button(controls, text="Search", command=search_staff_id).pack(side="left", padx=5)
    result = scrolledtext.ScrolledText(window, width=90, height=18, state="disabled")
    result.pack(fill="both", expand=True, padx=12, pady=8)

    def clock_in():
        staff_username = selected_staff["username"]
        if not staff_username:
            messagebox.showerror("Staff Required", "Search for a staff ID before clocking in.", parent=window)
            return
        now = datetime.now()
        with sqlite3.connect("users.db") as connection:
            rate_row = connection.execute(
                "SELECT hourly_rate FROM staff_rates WHERE username=?", (staff_username,)
            ).fetchone()
            rate = float(rate_row[0]) if rate_row else 0.0
            active = connection.execute(
                "SELECT id FROM staff_attendance WHERE username=? AND clock_out IS NULL", (staff_username,)
            ).fetchone()
            if active:
                messagebox.showerror("Already clocked in", "Clock out before starting another shift.", parent=window)
                return
            connection.execute(
                "INSERT INTO staff_attendance(username, work_date, clock_in, hourly_rate) VALUES(?,?,?,?)",
                (staff_username, now.date().isoformat(), now.isoformat(timespec="seconds"), rate),
            )
        refresh_attendance_log()
        refresh_staff_rates()
        messagebox.showinfo("Attendance", "Clock-in recorded.", parent=window)

    def clock_out():
        staff_username = selected_staff["username"]
        if not staff_username:
            messagebox.showerror("Staff Required", "Search for a staff ID before clocking out.", parent=window)
            return
        now = datetime.now()
        with sqlite3.connect("users.db") as connection:
            row = connection.execute(
                "SELECT id FROM staff_attendance WHERE username=? AND clock_out IS NULL ORDER BY id DESC LIMIT 1",
                (staff_username,),
            ).fetchone()
            if not row:
                messagebox.showerror("Not clocked in", "No open shift was found.", parent=window)
                return
            connection.execute("UPDATE staff_attendance SET clock_out=? WHERE id=?", (now.isoformat(timespec="seconds"), row[0]))
        refresh_attendance_log()
        refresh_staff_rates()
        messagebox.showinfo("Attendance", "Clock-out recorded.", parent=window)

    def report():
        start = simpledialog.askstring("Time report", "Start date (YYYY-MM-DD):", parent=window)
        if not start:
            return
        end = simpledialog.askstring("Time report", "End date (YYYY-MM-DD):", parent=window)
        try:
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
            if end_date < start_date:
                raise ValueError
        except (TypeError, ValueError):
            messagebox.showerror("Invalid dates", "Use valid dates in YYYY-MM-DD order.", parent=window)
            return
        query = "SELECT username, work_date, clock_in, clock_out, hourly_rate FROM staff_attendance WHERE work_date BETWEEN ? AND ?"
        params = [start, end]
        query += " ORDER BY work_date, username, clock_in"
        with sqlite3.connect("users.db") as connection:
            rows = connection.execute(query, params).fetchall()
        lines = ["STAFF TIME & PAYROLL REPORT", f"Period: {start} to {end}", ""]
        totals = {}
        for staff, day, began, finished, rate in rows:
            hours = max(0.0, (datetime.fromisoformat(finished) - datetime.fromisoformat(began)).total_seconds() / 3600) if finished else 0.0
            pay = hours * rate
            deduction_map = get_staff_deductions(staff)
            deduction_total = sum(float(data.get("amount", 0.0)) for data in deduction_map.values() if data.get("enabled"))
            net_pay = max(0.0, pay - deduction_total)
            totals[staff] = totals.get(staff, [0.0, 0.0, 0.0])
            totals[staff][0] += hours
            totals[staff][1] += pay
            totals[staff][2] += deduction_total
            lines.append(f"{day} | {staff} | {began[11:16]}–{finished[11:16] if finished else 'OPEN'} | {hours:.2f} hrs | gross {pay:.2f} | deductions {deduction_total:.2f} | net {net_pay:.2f}")
        lines.extend(["", "TOTALS"])
        lines.extend(f"{staff}: {values[0]:.2f} hours; gross {values[1]:.2f}; deductions {values[2]:.2f}" for staff, values in sorted(totals.items()))
        result.configure(state="normal")
        result.delete("1.0", "end")
        result.insert("1.0", "\n".join(lines) if rows else "No attendance records for this period.")
        result.configure(state="disabled")

    def individual_payslip():
        staff_username = selected_staff["username"]
        if not staff_username:
            messagebox.showerror("Staff Required", "Search for a staff ID before generating a payslip.", parent=window)
            return

        start = simpledialog.askstring("Individual Payslip", "Start date (YYYY-MM-DD):", parent=window)
        if not start:
            return
        end = simpledialog.askstring("Individual Payslip", "End date (YYYY-MM-DD):", parent=window)
        if not end:
            return
        try:
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
            if end_date < start_date:
                raise ValueError
        except (TypeError, ValueError):
            messagebox.showerror("Invalid dates", "Use valid dates in YYYY-MM-DD order.", parent=window)
            return

        with sqlite3.connect("users.db") as connection:
            employee = connection.execute(
                "SELECT COALESCE(employee_id, '') FROM users WHERE username=?", (staff_username,)
            ).fetchone()
            rows = connection.execute(
                """SELECT work_date, clock_in, clock_out, hourly_rate
                   FROM staff_attendance
                   WHERE username=? AND work_date BETWEEN ? AND ?
                   ORDER BY work_date, clock_in""",
                (staff_username, start, end),
            ).fetchall()

        if not rows:
            messagebox.showwarning("No Records", "No attendance records found for this employee and period.", parent=window)
            return

        gross = 0.0
        attendance_lines = []
        for day, began, finished, rate in rows:
            hours = max(0.0, (datetime.fromisoformat(finished) - datetime.fromisoformat(began)).total_seconds() / 3600) if finished else 0.0
            pay = hours * float(rate or 0)
            gross += pay
            attendance_lines.append(f"{day} | {hours:.2f} hrs | {pay:.2f}")

        deduction_map = get_staff_deductions(staff_username)
        deduction_order = ["SSS", "PhilHealth", "Pag-IBIG", "Withholding Tax", "Other"]
        popup = Toplevel(window)
        popup.title(f"Deduction Entries - {staff_username}")
        popup.geometry("540x430")
        popup.transient(window)
        popup.grab_set()

        ttk.Label(popup, text=f"Employee: {staff_username}", font=("Arial", 10, "bold")).pack(pady=(10, 4))
        ttk.Label(popup, text=f"Period: {start} to {end}", font=("Arial", 9)).pack(pady=(0, 8))

        deduction_inputs = {}
        for label in deduction_order:
            config = deduction_map.get(label, deduction_map.get("Others", deduction_map.get("Other", {"enabled": False, "amount": 0.0, "notes": ""})))
            row = tk.Frame(popup)
            row.pack(fill="x", padx=12, pady=4)
            enabled_var = tk.BooleanVar(value=bool(config.get("enabled", False)))
            amount_var = tk.StringVar(value=f"{float(config.get('amount', 0.0)):.2f}")
            notes_var = tk.StringVar(value=str(config.get("notes", "")))

            tk.Checkbutton(row, text=label, variable=enabled_var).pack(side="left")
            tk.Label(row, text="Amount:").pack(side="left", padx=(12, 4))
            tk.Entry(row, textvariable=amount_var, width=12).pack(side="left")
            tk.Label(row, text="Notes:").pack(side="left", padx=(12, 4))
            tk.Entry(row, textvariable=notes_var, width=20).pack(side="left")
            deduction_inputs[label] = {
                "enabled": enabled_var,
                "amount": amount_var,
                "notes": notes_var,
            }

        def finalize_payslip():
            deduction_total = 0.0
            enabled_list = []
            try:
                with sqlite3.connect("users.db") as connection:
                    for label in deduction_order:
                        config = deduction_inputs[label]
                        enabled = bool(config["enabled"].get())
                        amount_value = config["amount"].get().strip()
                        amount = float(amount_value) if amount_value else 0.0
                        if amount < 0:
                            raise ValueError(label)
                        if enabled:
                            deduction_total += amount
                            enabled_list.append((label, amount))
                        connection.execute(
                            """
                            INSERT INTO staff_deductions (username, deduction_type, enabled, amount, notes)
                            VALUES (?, ?, ?, ?, ?)
                            ON CONFLICT(username, deduction_type) DO UPDATE SET
                                enabled = excluded.enabled,
                                amount = excluded.amount,
                                notes = excluded.notes,
                                updated_at = CURRENT_TIMESTAMP
                            """,
                            (staff_username, label, 1 if enabled else 0, amount, config["notes"].get().strip()),
                        )
                    connection.commit()
            except ValueError as exc:
                messagebox.showerror("Invalid Amount", f"Deduction amount for {exc} must be zero or more.", parent=popup)
                return
            except sqlite3.Error as exc:
                messagebox.showerror("Database Error", f"Could not save deductions: {exc}", parent=popup)
                return

            net = max(0.0, gross - deduction_total)
            lines = [
                "INDIVIDUAL PAYSLIP",
                f"Employee: {staff_username}",
                f"Employee ID: {employee[0] if employee else '-'}",
                f"Period: {start} to {end}",
                "",
                "Attendance Details:",
            ]
            lines.extend(attendance_lines)
            lines.extend(["", "Itemized Deductions:"])
            if enabled_list:
                for label, amount in enabled_list:
                    lines.append(f"- {label}: ₱{amount:.2f}")
            else:
                lines.append("- No deductions selected")
            lines.extend([
                "",
                f"Gross Pay: ₱{gross:.2f}",
                f"Total Deductions: ₱{deduction_total:.2f}",
                f"NET PAY: ₱{net:.2f}",
            ])

            result.configure(state="normal")
            result.delete("1.0", "end")
            result.insert("1.0", "\n".join(lines))
            result.configure(state="disabled")
            popup.destroy()

        ttk.Button(popup, text="Generate Payslip", command=finalize_payslip, width=18).pack(pady=(12, 10))
        ttk.Button(popup, text="Cancel", command=popup.destroy, width=12).pack(pady=(0, 10))

    def print_payroll_report():
        report_text = result.get("1.0", "end-1c").strip()
        if not report_text or report_text.startswith("No attendance records"):
            messagebox.showwarning("Nothing to Print", "Generate a payroll report or payslip first.", parent=window)
            return
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", suffix=".txt", delete=False
            ) as report_file:
                report_file.write(report_text)
                report_path = report_file.name
            if platform.system() == "Windows":
                os.startfile(report_path, "print")
            else:
                printer = "lp" if subprocess.run(
                    ["which", "lp"], capture_output=True, text=True
                ).returncode == 0 else "lpr"
                subprocess.run([printer, report_path], check=True)
        except (OSError, subprocess.SubprocessError) as error:
            messagebox.showerror("Print Error", f"Could not print the report: {error}", parent=window)

    ttk.Button(controls, text="Clock In", command=clock_in).pack(side="left", padx=5)
    ttk.Button(controls, text="Clock Out", command=clock_out).pack(side="left", padx=5)
    ttk.Button(controls, text="Generate Time/Payroll Report", command=report).pack(side="left", padx=5)
    ttk.Button(controls, text="Print Overall Payroll", command=print_payroll_report).pack(side="left", padx=5)
    ttk.Button(controls, text="Generate Individual Payslip", command=individual_payslip).pack(side="left", padx=5)
    ttk.Button(controls, text="Print Individual Payslip", command=print_payroll_report).pack(side="left", padx=5)
    tk.Button(controls, text="Refresh Log", command=refresh_attendance_log).pack(side="left", padx=5)
    refresh_attendance_log()
    refresh_deductions_panel()
    return window


def open_sales_analytics_window(parent=None):
    """Display top-selling items and daily sales charts in a Tkinter window."""
    if Figure is None or FigureCanvasTkAgg is None:
        messagebox.showwarning(
            "Analytics Unavailable",
            "Install matplotlib to enable sales graphs.",
            parent=parent,
        )
        return

    analytics_win = Toplevel(parent) if parent is not None else Toplevel()
    analytics_win.title("Sales Analytics Dashboard")
    analytics_win.geometry("1100x720")
    analytics_win.minsize(900, 550)

    try:
        with sqlite3.connect("users.db") as connection:
            top_items = connection.execute(
                """
                SELECT i.item_name, COALESCE(SUM(si.quantity), 0) AS sold_units
                FROM inventory i
                LEFT JOIN sale_items si ON si.item_id = i.item_id
                GROUP BY i.item_id, i.item_name
                ORDER BY sold_units DESC, i.item_name COLLATE NOCASE ASC
                LIMIT 10
                """
            ).fetchall()

            daily_sales = connection.execute(
                """
                SELECT date(sale_date) AS sale_day, COALESCE(SUM(total_amount), 0.0) AS total_sales
                FROM sales
                GROUP BY date(sale_date)
                ORDER BY sale_day ASC
                """
            ).fetchall()
            sales_columns = _get_table_columns(connection, "sales")
            def sales_field(candidates, fallback="''"):
                field = next((name for name in candidates if name in sales_columns), None)
                return '"' + field.replace('"', '""') + '"' if field else fallback

            report_date_field = sales_field(("sale_date", "created_at", "date", "transaction_date"), "NULL")
            report_total_field = sales_field(("total_amount", "amount", "grand_total", "total"), "0")
            report_customer_field = sales_field(("customer_name", "customer", "client_name"))
            report_contact_field = sales_field(("contact_number", "customer_contact", "contact", "phone_number", "phone"))
            report_payment_field = sales_field(("payment_method", "payment_type", "method"))
            sales_report_rows = connection.execute(
                f"""SELECT date({report_date_field}), COALESCE({report_customer_field}, ''),
                           COALESCE({report_contact_field}, ''), COALESCE({report_payment_field}, ''),
                           COALESCE({report_total_field}, 0)
                    FROM sales ORDER BY date({report_date_field}) DESC"""
            ).fetchall()
    except sqlite3.Error as exc:
        messagebox.showerror("Analytics Error", f"Could not load sales analytics: {exc}", parent=analytics_win)
        analytics_win.destroy()
        return

    main = tk.Frame(analytics_win)
    main.pack(fill="both", expand=True, padx=12, pady=12)

    class TopItemsFrame(tk.LabelFrame):
        """Render the best-selling inventory items as a chart or empty state."""

        def display_items(self, items):
            sold_items = [
                (name or "Unknown", float(units or 0))
                for name, units in items
                if float(units or 0) > 0
            ]
            if not sold_items:
                tk.Label(
                    self,
                    text="No sales records found for salable items.",
                    fg="#666666",
                ).pack(pady=20)
                return

            names, values = zip(*sold_items)
            fig = Figure(figsize=(5.5, 4.2), dpi=100)
            axis = fig.add_subplot(111)
            axis.bar(names, values, color="#2E7D32")
            axis.set_title("Most Salable Items")
            axis.set_ylabel("Units Sold")
            axis.tick_params(axis="x", rotation=18)
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, master=self)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)

    top_items_frame = TopItemsFrame(main, text="Most Salable Items", padx=10, pady=10)
    top_items_frame.pack(fill="both", expand=True, padx=5, pady=5)
    top_items_frame.display_items(top_items)

    sales_frame = tk.LabelFrame(main, text="Sales Report", padx=10, pady=10)
    sales_frame.pack(fill="both", expand=True, padx=5, pady=5)
    period_controls = tk.Frame(sales_frame)
    period_controls.pack(fill="x", pady=(0, 6))

    tk.Label(period_controls, text="Sales period:").pack(side="left", padx=(0, 6))
    sales_period = tk.StringVar(value="Weekly")
    period_dropdown = ttk.Combobox(
        period_controls,
        textvariable=sales_period,
        values=("Daily", "Weekly", "Monthly", "Yearly"),
        state="readonly",
        width=12,
    )
    period_dropdown.pack(side="left", padx=(0, 10))

    tk.Label(period_controls, text="From:").pack(side="left", padx=(0, 4))
    start_date_var = tk.StringVar()
    start_date_entry = ttk.Entry(period_controls, textvariable=start_date_var, width=12)
    start_date_entry.pack(side="left")

    tk.Label(period_controls, text="To:").pack(side="left", padx=(8, 4))
    end_date_var = tk.StringVar()
    end_date_entry = ttk.Entry(period_controls, textvariable=end_date_var, width=12)
    end_date_entry.pack(side="left")

    ttk.Button(period_controls, text="Apply", command=lambda: update_sales_chart()).pack(side="left", padx=(10, 0))

    def export_sales_report_pdf():
        start_value = start_date_var.get().strip()
        end_value = end_date_var.get().strip()
        start_date = None
        end_date = None

        try:
            if start_value:
                start_date = datetime.strptime(start_value, "%Y-%m-%d").date()
            if end_value:
                end_date = datetime.strptime(end_value, "%Y-%m-%d").date()
            if start_date and end_date and end_date < start_date:
                raise ValueError("End date must be on or after the start date.")
        except ValueError as exc:
            messagebox.showerror(
                "Invalid Date Range",
                str(exc) if str(exc) else "Use valid YYYY-MM-DD dates.",
                parent=analytics_win,
            )
            return

        filtered_rows = []
        total_sales = 0.0
        for day, customer, contact, method, total in sales_report_rows:
            try:
                sale_day = datetime.fromisoformat(str(day)).date()
            except (TypeError, ValueError):
                continue
            if start_date and sale_day < start_date:
                continue
            if end_date and sale_day > end_date:
                continue
            amount = _to_float(total)
            total_sales += amount
            filtered_rows.append((day, customer, contact, method, amount))

        if not filtered_rows:
            messagebox.showinfo(
                "No Sales Found",
                "No sales records are available for the selected date range.",
                parent=analytics_win,
            )
            return

        pdf_path = filedialog.asksaveasfilename(
            parent=analytics_win,
            title="Export Sales Report as PDF",
            defaultextension=".pdf",
            initialfile=f"sales_report_{start_value or 'all'}_{end_value or 'all'}.pdf",
            filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
        )
        if not pdf_path:
            return

        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import landscape, letter
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import inch
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
        except ImportError:
            messagebox.showinfo(
                "Installing ReportLab",
                "ReportLab is required for PDF export. It is being installed now.",
                parent=analytics_win,
            )
            subprocess.check_call([__import__('sys').executable, "-m", "pip", "install", "--upgrade", "reportlab"])
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import landscape, letter
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import inch
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

        def pdf_text(value):
            return (str(value or "")
                    .replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;"))

        styles = getSampleStyleSheet()
        cell_style = styles["BodyText"]
        cell_style.fontSize = 8
        cell_style.leading = 9

        table_data = [[
            Paragraph("Date", cell_style),
            Paragraph("Customer Name", cell_style),
            Paragraph("Contact Number", cell_style),
            Paragraph("Payment Method", cell_style),
            Paragraph("Total", cell_style),
        ]]
        for day, customer, contact, method, amount in filtered_rows:
            table_data.append([
                Paragraph(pdf_text(day), cell_style),
                Paragraph(pdf_text(customer), cell_style),
                Paragraph(pdf_text(contact), cell_style),
                Paragraph(pdf_text(method), cell_style),
                Paragraph(pdf_text(f"₱{amount:,.2f}"), cell_style),
            ])

        table = Table(
            table_data,
            colWidths=[1.15 * inch, 2.25 * inch, 1.55 * inch, 1.55 * inch, 1.25 * inch],
            repeatRows=1,
        )
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5597")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#A6A6A6")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EAF0F8")]),
            ("ALIGN", (4, 1), (4, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))

        period_text = f"Period: {start_value or 'All dates'} to {end_value or 'All dates'}"
        document = SimpleDocTemplate(
            pdf_path,
            pagesize=landscape(letter),
            leftMargin=0.35 * inch,
            rightMargin=0.35 * inch,
            topMargin=0.35 * inch,
            bottomMargin=0.35 * inch,
            title="Sales Report",
        )
        document.build([
            Paragraph("Sales Report", styles["Title"]),
            Paragraph(pdf_text(period_text), styles["Normal"]),
            Paragraph(f"Total transactions: {len(filtered_rows)}", styles["Normal"]),
            Paragraph(f"Total sales: ₱{total_sales:,.2f}", styles["Heading2"]),
            table,
        ])
        messagebox.showinfo(
            "PDF Exported",
            f"Sales report exported to:\n{pdf_path}",
            parent=analytics_win,
        )

    chart_container = tk.Frame(sales_frame)
    chart_container.pack(fill="both", expand=True)

    report_frame = ttk.LabelFrame(sales_frame, text="Sales Transactions", padding=6)
    report_frame.pack(fill="both", expand=True, pady=(8, 0))
    report_columns = ("Date", "Customer Name", "Contact Number", "Payment Method", "Total")
    report_tree = ttk.Treeview(report_frame, columns=report_columns, show="headings", height=7)
    for column, width in zip(report_columns, (120, 190, 140, 130, 110)):
        report_tree.heading(column, text=column)
        report_tree.column(column, width=width, minwidth=80,
                           anchor="e" if column == "Total" else "w")
    report_scrollbar = ttk.Scrollbar(report_frame, orient="vertical", command=report_tree.yview)
    report_tree.configure(yscrollcommand=report_scrollbar.set)
    report_tree.pack(side="left", fill="both", expand=True)
    report_scrollbar.pack(side="right", fill="y")

    def update_sales_chart(_event=None):
        for child in chart_container.winfo_children():
            child.destroy()

        start_value = start_date_var.get().strip()
        end_value = end_date_var.get().strip()
        start_date = None
        end_date = None

        if start_value:
            try:
                start_date = datetime.strptime(start_value, "%Y-%m-%d").date()
            except ValueError:
                messagebox.showerror("Invalid Date", "Start date must be in YYYY-MM-DD format.", parent=sales_frame)
                return

        if end_value:
            try:
                end_date = datetime.strptime(end_value, "%Y-%m-%d").date()
            except ValueError:
                messagebox.showerror("Invalid Date", "End date must be in YYYY-MM-DD format.", parent=sales_frame)
                return

        if start_date and end_date and end_date < start_date:
            messagebox.showerror("Invalid Date Range", "End date must be on or after the start date.", parent=sales_frame)
            return

        filtered_sales = []
        for day, total in daily_sales:
            try:
                sale_day = datetime.fromisoformat(day).date()
            except (TypeError, ValueError):
                continue
            if start_date and sale_day < start_date:
                continue
            if end_date and sale_day > end_date:
                continue
            filtered_sales.append((day, total))

        report_tree.delete(*report_tree.get_children())
        for day, customer, contact, method, total in sales_report_rows:
            try:
                sale_day = datetime.fromisoformat(str(day)).date()
            except (TypeError, ValueError):
                continue
            if start_date and sale_day < start_date:
                continue
            if end_date and sale_day > end_date:
                continue
            report_tree.insert(
                "", tk.END,
                values=(day or "", customer or "", contact or "", method or "",
                        f"₱{_to_float(total):,.2f}"),
            )

        grouped_sales = {}
        period = sales_period.get()
        for day, total in filtered_sales:
            try:
                sale_day = datetime.fromisoformat(day).date()
            except (TypeError, ValueError):
                continue
            if period == "Daily":
                label = sale_day.strftime("%Y-%m-%d")
            elif period == "Weekly":
                iso_year, iso_week, _ = sale_day.isocalendar()
                label = f"{iso_year}-W{iso_week:02d}"
            elif period == "Monthly":
                label = sale_day.strftime("%Y-%m")
            else:
                label = sale_day.strftime("%Y")
            grouped_sales[label] = grouped_sales.get(label, 0.0) + float(total or 0)

        if not grouped_sales or not any(grouped_sales.values()):
            tk.Label(chart_container, text="No sales data found for the selected date range.", fg="#666666").pack(pady=20)
            return

        labels = sorted(grouped_sales)
        fig2 = Figure(figsize=(7.2, 4.4), dpi=100)
        ax2 = fig2.add_subplot(111)
        ax2.plot(labels, [grouped_sales[label] for label in labels], color="#1565C0", marker="o", linewidth=2)
        ax2.set_title(f"{period} Sales Revenue")
        ax2.set_xlabel(period)
        ax2.set_ylabel("Sales (₱)")
        ax2.grid(True, linestyle="--", alpha=0.4)
        ax2.tick_params(axis="x", rotation=18)
        fig2.tight_layout()
        canvas2 = FigureCanvasTkAgg(fig2, master=chart_container)
        canvas2.draw()
        canvas2.get_tk_widget().pack(fill="both", expand=True)

    if daily_sales:
        valid_dates = []
        for day, _ in daily_sales:
            try:
                valid_dates.append(datetime.fromisoformat(day).date())
            except (TypeError, ValueError):
                continue
        if valid_dates:
            start_date_var.set(min(valid_dates).strftime("%Y-%m-%d"))
            end_date_var.set(max(valid_dates).strftime("%Y-%m-%d"))

    period_dropdown.bind("<<ComboboxSelected>>", update_sales_chart)
    start_date_entry.bind("<Return>", update_sales_chart)
    end_date_entry.bind("<Return>", update_sales_chart)
    update_sales_chart()

    ttk.Button(analytics_win, text="Close", command=analytics_win.destroy).pack(pady=(0, 12))


def _get_table_columns(connection_obj, table_name):
    """Return the column names for a SQLite table."""
    try:
        return {row[1] for row in connection_obj.execute(f"PRAGMA table_info({table_name})")}
    except sqlite3.Error:
        return set()


def _to_float(value, default=0.0):
    """Safely coerce a DB value into a float."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def get_sales_salability_data():
    """Build summary data for sales and product salability analytics."""
    with sqlite3.connect("users.db") as connection:
        inventory_columns = _get_table_columns(connection, "inventory")
        sales_columns = _get_table_columns(connection, "sales")
        sale_items_columns = _get_table_columns(connection, "sale_items")

        item_id_field = "item_id" if "item_id" in inventory_columns else "product_id" if "product_id" in inventory_columns else "id"
        item_name_field = "item_name" if "item_name" in inventory_columns else "name" if "name" in inventory_columns else "product_name"
        stock_field = "stock_quantity" if "stock_quantity" in inventory_columns else "quantity" if "quantity" in inventory_columns else "remaining_stock"
        price_field = "selling_price" if "selling_price" in inventory_columns else "unit_price" if "unit_price" in inventory_columns else "price" if "price" in inventory_columns else None
        category_field = "category" if "category" in inventory_columns else "product_category" if "product_category" in inventory_columns else "department" if "department" in inventory_columns else None

        sale_item_id_field = "item_id" if "item_id" in sale_items_columns else "product_id" if "product_id" in sale_items_columns else None
        sale_quantity_field = "quantity" if "quantity" in sale_items_columns else "qty" if "qty" in sale_items_columns else "units" if "units" in sale_items_columns else None

        sales_date_field = "sale_date" if "sale_date" in sales_columns else "created_at" if "created_at" in sales_columns else "date" if "date" in sales_columns else "transaction_date"
        sales_total_field = "total_amount" if "total_amount" in sales_columns else "amount" if "amount" in sales_columns else "grand_total" if "grand_total" in sales_columns else "total"

        inventory_rows = connection.execute(
            f"""
            SELECT {item_id_field} AS item_id,
                   {item_name_field} AS item_name,
                   {f'COALESCE(' + category_field + ", 'General') AS category" if category_field else "'General' AS category"},
                   COALESCE({stock_field}, 0) AS stock_on_hand,
                   COALESCE({price_field}, 0) AS unit_price
            FROM inventory
            ORDER BY item_name COLLATE NOCASE ASC
            """
        ).fetchall()

        if sale_item_id_field and sale_quantity_field:
            movement_rows = connection.execute(
                f"""
                SELECT {sale_item_id_field} AS item_id,
                       COALESCE(SUM({sale_quantity_field}), 0) AS sold_units
                FROM sale_items
                GROUP BY {sale_item_id_field}
                """
            ).fetchall()
        else:
            movement_rows = []

        movement_map = {row[0]: _to_float(row[1], 0.0) for row in movement_rows}

        product_rows = []
        for item_id, item_name, category, stock_on_hand, unit_price in inventory_rows:
            sold_units = movement_map.get(item_id, 0.0)
            stock_value = _to_float(stock_on_hand, 0.0)
            price_value = _to_float(unit_price, 0.0)
            revenue = sold_units * price_value
            total_available = sold_units + max(stock_value, 0.0)
            salability = ((sold_units / total_available) * 100.0) if total_available > 0 else 0.0
            product_rows.append(
                {
                    "item_id": item_id,
                    "item_name": item_name,
                    "category": category or "General",
                    "stock_on_hand": stock_value,
                    "sold_units": sold_units,
                    "unit_price": price_value,
                    "revenue": revenue,
                    "salability_score": salability,
                }
            )

        product_rows.sort(key=lambda item: (-item["sold_units"], -item["salability_score"], str(item["item_name"]).lower()))

        daily_rows = connection.execute(
            f"""
            SELECT date({sales_date_field}) AS sale_day,
                   COALESCE(SUM({sales_total_field}), 0.0) AS total_sales,
                   COALESCE((
                       SELECT SUM(si.{sale_quantity_field})
                       FROM sale_items si
                       JOIN sales s2 ON s2.sale_id = si.sale_id
                       WHERE date(s2.{sales_date_field}) = date({sales_date_field})
                   ), 0) AS total_units
            FROM sales
            GROUP BY date({sales_date_field})
            ORDER BY sale_day ASC
            """
        ).fetchall()

        summary = {
            "top_products": product_rows[:10],
            "daily_sales": [
                {
                    "date": row[0],
                    "sales_total": _to_float(row[1], 0.0),
                    "units_sold": _to_float(row[2], 0.0),
                }
                for row in daily_rows
            ],
            "total_revenue": sum(_to_float(item["revenue"], 0.0) for item in product_rows),
            "total_units_sold": sum(_to_float(item["sold_units"], 0.0) for item in product_rows),
            "top_seller": max(product_rows, key=lambda item: item["sold_units"], default={"item_name": "No sales data", "sold_units": 0.0}),
        }
        return summary


class SalesSalabilityAnalytics:
    """Tkinter dashboard for sales and product movement salability analytics."""

    def __init__(self, parent=None):
        self.parent = parent
        self.window = Toplevel(parent) if parent is not None else Toplevel()
        self.window.title("Sales & Product Movement Analytics")
        self.window.geometry("1200x760")
        self.window.minsize(980, 620)
        self._build_ui()

    def _build_ui(self):
        if Figure is None or FigureCanvasTkAgg is None:
            tk.Label(self.window, text="Matplotlib is required for analytics charts.", fg="#666666").pack(padx=12, pady=24)
            ttk.Button(self.window, text="Close", command=self.window.destroy).pack(pady=(0, 12))
            return

        data = get_sales_salability_data()
        products = data.get("top_products", [])
        daily_sales = data.get("daily_sales", [])

        main = tk.Frame(self.window, bg="#f3f6f9")
        main.pack(fill="both", expand=True, padx=12, pady=12)

        summary_frame = tk.Frame(main)
        summary_frame.pack(fill="x", pady=(0, 10))

        def stat_card(parent, title, value, color="#1565C0"):
            card = tk.Frame(parent, padx=14, pady=12, bg="#ffffff", bd=1, relief=tk.SOLID)
            card.pack(side=tk.LEFT, fill=tk.Y, expand=True, padx=5)
            tk.Label(card, text=title, fg="#555555", bg="#ffffff", font=("Arial", 9, "bold")).pack(anchor="w")
            tk.Label(card, text=value, fg=color, bg="#ffffff", font=("Arial", 16, "bold")).pack(anchor="w", pady=(6, 0))
            return card

        summary_name = data["top_seller"].get("item_name", "No product") if data.get("top_seller") else "No product"
        summary_units = data["top_seller"].get("sold_units", 0.0) if data.get("top_seller") else 0.0
        revenue_total = sum(item["revenue"] for item in products) if products else 0.0
        total_units = sum(item["sold_units"] for item in products) if products else 0.0

        stat_card(summary_frame, "Top Seller", f"{summary_name}", "#1565C0")
        stat_card(summary_frame, "Units Sold", f"{total_units:.0f}", "#2E7D32")
        stat_card(summary_frame, "Revenue", f"₱{revenue_total:,.2f}", "#EF6C00")
        stat_card(summary_frame, "Best Salability", f"{max((item['salability_score'] for item in products), default=0.0):.1f}%", "#6A1B9A")

        charts = tk.Frame(main)
        charts.pack(fill="both", expand=True)

        top_products_frame = tk.LabelFrame(charts, text="Most Salable Products", padx=10, pady=10)
        top_products_frame.pack(side=tk.LEFT, fill="both", expand=True, padx=(0, 8))

        if products:
            fig1 = Figure(figsize=(5.4, 3.8), dpi=100)
            ax1 = fig1.add_subplot(111)
            product_names = [str(item["item_name"]) for item in products[:8]]
            product_units = [float(item["sold_units"]) for item in products[:8]]
            ax1.bar(product_names, product_units, color="#2E7D32")
            ax1.set_title("Top Product Movement")
            ax1.set_ylabel("Units Sold")
            ax1.tick_params(axis="x", rotation=18)
            fig1.tight_layout()
            canvas1 = FigureCanvasTkAgg(fig1, master=top_products_frame)
            canvas1.draw()
            canvas1.get_tk_widget().pack(fill="both", expand=True)
        else:
            tk.Label(top_products_frame, text="No product movement data found.", fg="#666666").pack(pady=20)

        daily_sales_frame = tk.LabelFrame(charts, text="Daily Sales Trend", padx=10, pady=10)
        daily_sales_frame.pack(side=tk.RIGHT, fill="both", expand=True)

        if daily_sales:
            fig2 = Figure(figsize=(6.2, 3.8), dpi=100)
            ax2 = fig2.add_subplot(111)
            labels = [item["date"] for item in daily_sales[-14:]]
            values = [float(item["sales_total"]) for item in daily_sales[-14:]]
            ax2.plot(labels, values, color="#1565C0", marker="o", linewidth=2)
            ax2.set_title("Daily Sales Revenue")
            ax2.set_ylabel("Sales (₱)")
            ax2.grid(True, linestyle="--", alpha=0.4)
            ax2.tick_params(axis="x", rotation=20)
            fig2.tight_layout()
            canvas2 = FigureCanvasTkAgg(fig2, master=daily_sales_frame)
            canvas2.draw()
            canvas2.get_tk_widget().pack(fill="both", expand=True)
        else:
            tk.Label(daily_sales_frame, text="No daily sales data found.", fg="#666666").pack(pady=20)

        detail_frame = tk.LabelFrame(main, text="Product Salability Summary", padx=8, pady=8)
        detail_frame.pack(fill="both", expand=True, pady=(10, 0))

        columns = ("Product", "Category", "Sold", "Stock", "Salability", "Revenue")
        tree = ttk.Treeview(detail_frame, columns=columns, show="headings")
        tree.heading("Product", text="Product")
        tree.heading("Category", text="Category")
        tree.heading("Sold", text="Sold")
        tree.heading("Stock", text="Stock")
        tree.heading("Salability", text="Salability")
        tree.heading("Revenue", text="Revenue")
        tree.column("Product", width=220, anchor="w")
        tree.column("Category", width=140, anchor="center")
        tree.column("Sold", width=80, anchor="center")
        tree.column("Stock", width=90, anchor="center")
        tree.column("Salability", width=110, anchor="center")
        tree.column("Revenue", width=120, anchor="e")
        tree.pack(fill="both", expand=True)

        if products:
            for item in products[:15]:
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        item["item_name"],
                        item["category"],
                        f"{item['sold_units']:.0f}",
                        f"{item['stock_on_hand']:.0f}",
                        f"{item['salability_score']:.1f}%",
                        f"₱{item['revenue']:.2f}",
                    ),
                )
        else:
            tree.insert("", tk.END, values=("No product data", "-", "0", "0", "0%", "₱0.00"))

        ttk.Button(self.window, text="Close", command=self.window.destroy).pack(pady=(10, 12))


def open_sales_salability_analytics_window(parent=None):
    """Open the sales and product movement analytics dashboard."""
    return SalesSalabilityAnalytics(parent=parent)


# ========================== QR PH Payment Module ==========================
class QRPhPayment:
    """QR PH payload builder and QR-code image helper for POS payments."""

    @staticmethod
    def emv_field(tag, value):
        value = "" if value is None else str(value)
        if len(value) >= 100:
            return f"{tag}{len(value):04d}{value}"
        return f"{tag}{len(value):02d}{value}"

    @staticmethod
    def crc16(payload):
        crc = 0xFFFF
        for byte in payload.encode("utf-8"):
            crc ^= byte << 8
            for _ in range(8):
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
        return f"{crc:04X}"

    @classmethod
    def build_payload(cls, merchant_name, merchant_city="Manila", amount=0,
                      merchant_account="", reference="", country="PH"):
        """Build an EMV-style QR PH payload.

        merchant_account must be an account/value assigned by the configured
        bank or payment gateway. A real merchant should get the payment
        format from that provider rather than inventing merchant identifiers.
        """
        amount = float(amount or 0)
        payload = cls.emv_field("00", "01")
        payload += cls.emv_field("01", "11" if amount > 0 else "12")
        if merchant_account:
            payload += cls.emv_field(
                "26",
                cls.emv_field("00", "QR.PH") + cls.emv_field("01", merchant_account),
            )
        payload += cls.emv_field("52", "0000")
        payload += cls.emv_field("53", "608")
        if amount > 0:
            payload += cls.emv_field("54", f"{amount:.2f}")
        payload += cls.emv_field("58", country)
        payload += cls.emv_field("59", merchant_name or "Merchant")
        payload += cls.emv_field("60", merchant_city or "Manila")
        if reference:
            payload += cls.emv_field("62", cls.emv_field("05", reference))
        payload += "6304"
        return payload + cls.crc16(payload)

    @staticmethod
    def generate_qr_image(payload, size=8):
        try:
            import qrcode
        except ImportError:
            raise RuntimeError("QR generation requires the 'qrcode' package.")
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=size,
            border=4,
        )
        qr.add_data(payload)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white").convert("RGB")


class QRPhPaymentWindow:
    """Tkinter QR PH payment window that generates and optionally scans QR codes."""

    def __init__(self, parent=None, amount=0.0, merchant_name="Merchant",
                 merchant_city="Manila", merchant_account="", reference="",
                 on_paid=None):
        self.parent = parent
        self.amount = float(amount or 0)
        self.merchant_name = merchant_name
        self.merchant_city = merchant_city
        self.reference = reference or f"POS-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.on_paid = on_paid
        self.camera = None

        self.window = tk.Toplevel(parent) if parent is not None else tk.Tk()
        self.window.title("QR PH Payment")
        self.window.geometry("760x560")

        left = tk.Frame(self.window)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=12)
        right = tk.Frame(self.window)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=12, pady=12)

        tk.Label(left, text="Scan to Pay", font=("Segoe UI", 16, "bold")).pack(pady=(0, 8))
        self.qr_label = tk.Label(left)
        self.qr_label.pack()

        tk.Label(right, text="Payment Details", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(right, text=f"Amount: ₱{self.amount:.2f}", font=("Segoe UI", 12)).pack(anchor="w", pady=(12, 4))
        tk.Label(right, text=f"Reference: {self.reference}", wraplength=230).pack(anchor="w", pady=4)

        ttk.Label(right, text="Merchant account").pack(anchor="w", pady=(12, 2))
        self.account_var = tk.StringVar(value=merchant_account)
        ttk.Entry(right, textvariable=self.account_var, width=28).pack(anchor="w")

        ttk.Label(right, text="Scanned customer QR").pack(anchor="w", pady=(12, 2))
        self.scanned_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.scanned_var, width=28).pack(anchor="w")

        ttk.Button(right, text="Generate QR", command=self.generate).pack(fill="x", pady=(12, 4))
        ttk.Button(right, text="Start/Stop Camera", command=self.toggle_camera).pack(fill="x", pady=4)
        ttk.Button(right, text="Confirm Payment", command=self.confirm_payment).pack(fill="x", pady=4)
        ttk.Button(right, text="Close", command=self.close).pack(fill="x", pady=(12, 0))

        self.status_var = tk.StringVar(value="Ready")
        tk.Label(left, textvariable=self.status_var, fg="#555555").pack(pady=8)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.generate()

    def generate(self):
        try:
            self.payload = QRPhPayment.build_payload(
                merchant_name=self.merchant_name,
                merchant_city=self.merchant_city,
                amount=self.amount,
                merchant_account=self.account_var.get().strip(),
                reference=self.reference,
            )
            image = QRPhPayment.generate_qr_image(self.payload)
            from PIL import ImageTk
            self.qr_photo = ImageTk.PhotoImage(image)
            self.qr_label.configure(image=self.qr_photo)
            self.status_var.set("QR generated. PSP confirmation is required.")
        except Exception as exc:
            self.status_var.set(f"QR error: {exc}")

    def toggle_camera(self):
        if self.camera is not None:
            self.close_camera()
            return
        try:
            import cv2
        except ImportError:
            self.status_var.set("Camera scanning requires 'opencv-python'.")
            return
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            self.status_var.set("No camera found.")
            return
        self.status_var.set("Scanning camera for QR...")
        self.camera_loop()

    def camera_loop(self):
        if self.camera is None:
            return
        import cv2
        ok, frame = self.camera.read()
        if ok:
            value, _, _ = cv2.QRCodeDetector().detectAndDecode(frame)
            if value:
                self.scanned_var.set(value)
                self.status_var.set("QR detected.")
                self.close_camera()
                return
        self.window.after(100, self.camera_loop)

    def close_camera(self):
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        self.status_var.set("Camera stopped.")

    def confirm_payment(self):
        """Send confirmed payment data to the POS callback.

        In production this method should be triggered only by a signed PSP
        webhook or verified API status response, never by QR display alone.
        """
        result = {
            "method": "QR PH",
            "amount": self.amount,
            "reference": self.reference,
            "status": "paid",
            "scanned_qr": self.scanned_var.get().strip(),
            "qr_payload": getattr(self, "payload", ""),
        }
        if callable(self.on_paid):
            try:
                self.on_paid(result)
            except Exception as exc:
                self.status_var.set(f"POS callback error: {exc}")
                return
        self.status_var.set("Payment confirmed and ready for POS posting.")

    def close(self):
        self.close_camera()
        self.window.destroy()


def open_qr_ph_payment_window(parent=None, amount=0.0, merchant_name="Merchant",
                              merchant_city="Manila", merchant_account="",
                              reference="", on_paid=None):
    """Open QR PH payment and pass confirmed status to the POS callback."""
    return QRPhPaymentWindow(
        parent=parent,
        amount=amount,
        merchant_name=merchant_name,
        merchant_city=merchant_city,
        merchant_account=merchant_account,
        reference=reference,
        on_paid=on_paid,
    )


class EWalletPaymentWindow:
    """Provider-neutral e-cash checkout; payment status must come from a PSP."""

    METHODS = ("GCash", "Maya", "QR PH", "Bank transfer", "Other e-wallet")

    def __init__(self, parent=None, amount=0.0, reference="",
                 on_payment_requested=None, on_paid=None):
        self.amount = float(amount or 0)
        self.reference = reference or f"POS-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.on_payment_requested = on_payment_requested
        self.on_paid = on_paid
        self.window = tk.Toplevel(parent) if parent is not None else tk.Tk()
        self.window.title("E-cash Payment")
        self.window.geometry("440x330")

        body = ttk.Frame(self.window, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="E-cash checkout", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(body, text=f"Amount: ₱{self.amount:,.2f}").pack(anchor="w", pady=(12, 4))
        ttk.Label(body, text=f"Reference: {self.reference}").pack(anchor="w", pady=4)

        ttk.Label(body, text="Payment method").pack(anchor="w", pady=(12, 2))
        self.method_var = tk.StringVar(value=self.METHODS[0])
        ttk.Combobox(body, textvariable=self.method_var, values=self.METHODS,
                     state="readonly").pack(fill="x")
        self.status_var = tk.StringVar(value="Choose a method and create a payment request.")
        ttk.Label(body, textvariable=self.status_var, wraplength=390).pack(anchor="w", pady=12)
        self.request_button = ttk.Button(body, text="Create Payment Request", command=self.create_payment_request)
        self.request_button.pack(fill="x", pady=4)
        ttk.Button(body, text="Close", command=self.window.destroy).pack(fill="x", pady=4)

    def create_payment_request(self):
        if self.amount <= 0 or self.amount != self.amount:
            self.status_var.set("Enter a valid payment amount greater than zero.")
            return
        result = {
            "method": self.method_var.get(),
            "amount": self.amount,
            "reference": self.reference,
            "status": "pending",
        }
        try:
            instructions = self.on_payment_requested(result) if callable(self.on_payment_requested) else None
        except Exception as exc:
            self.status_var.set(f"Payment request failed: {exc}")
            return
        self.request_button.configure(state="disabled")
        detail = ""
        if isinstance(instructions, dict):
            detail = instructions.get("instructions") or instructions.get("payment_url") or ""
        self.status_var.set("Payment pending. Complete payment using the provider instructions. "
                            "This POS will post it only after provider verification. " + str(detail))

    def apply_verified_status(self, verified_result):
        """Post a payment only after trusted backend code verifies the PSP response.

        Call this from the application's verified webhook/API handler, not from
        customer input. The backend must validate signatures, amount, currency,
        merchant account, and reference before calling this method.
        """
        if not isinstance(verified_result, dict):
            return False
        try:
            verified_amount = float(verified_result.get("amount", -1))
        except (TypeError, ValueError, OverflowError):
            verified_amount = -1
        if (verified_result.get("status") != "paid"
                or str(verified_result.get("reference", "")) != self.reference
                or verified_amount != self.amount):
            self.status_var.set("Payment is not verified or does not match this order.")
            return False
        result = dict(verified_result)
        result["method"] = self.method_var.get()
        try:
            if callable(self.on_paid):
                self.on_paid(result)
        except Exception as exc:
            self.status_var.set(f"POS callback error: {exc}")
            return False
        self.status_var.set("Provider-verified payment confirmed and ready for POS posting.")
        return True


def open_ecash_payment_window(parent=None, amount=0.0, reference="",
                              on_payment_requested=None, on_paid=None):
    """Open GCash/Maya/QR PH/bank-transfer checkout via configured PSP callbacks."""
    return EWalletPaymentWindow(
        parent=parent,
        amount=amount,
        reference=reference,
        on_payment_requested=on_payment_requested,
        on_paid=on_paid,
)    


# Receipt ledger helpers. These provide a local SQLite implementation for this
# desktop application; production deployment should still be reviewed against
# the applicable BIR registration, invoicing, and record-retention rules.
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import re

_RECEIPT_CENT = Decimal("0.01")
_RECEIPT_TIN_PATTERN = re.compile(r"^\d{3}-\d{3}-\d{3}-\d{3}$")


def _receipt_decimal(value, field_name="amount"):
    """Convert a monetary input to Decimal without passing through float."""
    try:
        value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid decimal amount") from exc
    if not value.is_finite():
        raise ValueError(f"{field_name} must be finite")
    return value.quantize(_RECEIPT_CENT, rounding=ROUND_HALF_UP)


def calculate_receipt_tax(total, business_type="VAT"):
    """Return tax breakdown values for the supplied gross total."""
    gross = _receipt_decimal(total, "total")
    if gross < 0:
        raise ValueError("total cannot be negative")
    kind = str(business_type).upper().replace("-", "-")
    if kind == "VAT":
        vatable = (gross / Decimal("1.12")).quantize(_RECEIPT_CENT, rounding=ROUND_HALF_UP)
        return {
            "vatable_sales": vatable,
            "vat_exempt_sales": Decimal("0.00"),
            "zero_rated_sales": Decimal("0.00"),
            "vat_amount": (gross - vatable).quantize(_RECEIPT_CENT),
            "percentage_tax": Decimal("0.00"),
            "total_amount": gross,
        }
    if kind == "NONVAT":
        return {
            "vatable_sales": Decimal("0.00"),
            "vat_exempt_sales": gross,
            "zero_rated_sales": Decimal("0.00"),
            "vat_amount": Decimal("0.00"),
            "percentage_tax": (gross * Decimal("0.03")).quantize(_RECEIPT_CENT, rounding=ROUND_HALF_UP),
            "total_amount": gross,
        }
    if kind == "VAT-EXEMPT":
        return {
            "vatable_sales": Decimal("0.00"),
            "vat_exempt_sales": gross,
            "zero_rated_sales": Decimal("0.00"),
            "vat_amount": Decimal("0.00"),
            "percentage_tax": Decimal("0.00"),
            "total_amount": gross,
        }
    raise ValueError("business_type must be VAT, NONVAT, or VAT-EXEMPT")


def initialize_receipt_ledger(database="users.db"):
    """Create append-oriented receipt sequence, receipt, and audit tables."""
    with sqlite3.connect(database) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""CREATE TABLE IF NOT EXISTS receipt_sequences (
            year INTEGER PRIMARY KEY, next_number INTEGER NOT NULL CHECK(next_number > 0)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS bir_receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT NOT NULL UNIQUE,
            document_type TEXT NOT NULL CHECK(document_type IN
                ('SALES_INVOICE','SERVICE_INVOICE','CREDIT_MEMO','DEBIT_MEMO')),
            business_tin TEXT NOT NULL,
            business_type TEXT NOT NULL CHECK(business_type IN ('VAT','NONVAT','VAT-EXEMPT')),
            issue_date TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            customer_tin TEXT,
            total_amount TEXT NOT NULL,
            payload TEXT NOT NULL,
            receipt_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ISSUED' CHECK(status IN ('ISSUED','VOIDED','CREDITED')),
            void_reason TEXT,
            created_by TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_id INTEGER,
            who TEXT NOT NULL,
            event_time TEXT NOT NULL,
            ip TEXT,
            action TEXT NOT NULL,
            detail TEXT,
            FOREIGN KEY(receipt_id) REFERENCES bir_receipts(id)
        )""")
        # Receipt documents and their serials are historical records.
        conn.execute("""CREATE TRIGGER IF NOT EXISTS prevent_receipt_delete
            BEFORE DELETE ON bir_receipts BEGIN
                SELECT RAISE(ABORT, 'issued receipt records cannot be deleted');
            END""")


class receipt_no:
    """Validated receipt-number value object for the invoice ledger."""

    _PATTERN = re.compile(
        r"^(?P<prefix>[A-Z][A-Z0-9]*)-(?P<year>\d{4})-(?P<serial>\d{6,})$"
    )

    def __init__(self, value=None, *, year=None, serial=None, prefix="INV"):
        self.prefix = self._normalize_prefix(prefix)
        self.value = None
        if value is not None:
            self.set(value)
        elif year is not None or serial is not None:
            if year is None or serial is None:
                raise ValueError("year and serial must be supplied together")
            self.set_parts(year, serial)

    @staticmethod
    def _normalize_prefix(prefix):
        prefix = str(prefix or "").strip().upper()
        if not re.fullmatch(r"[A-Z][A-Z0-9]*", prefix):
            raise ValueError("prefix must start with a letter and contain only letters or digits")
        return prefix

    @classmethod
    def validate(cls, value):
        """Return whether a string follows the PREFIX-YYYY-NNNNNN format."""
        return isinstance(value, str) and cls._PATTERN.fullmatch(value.strip().upper()) is not None

    def initialize(self, value=None, *, year=None, serial=None):
        """Initialize from a complete number or year/serial components."""
        if value is not None:
            return self.set(value)
        if year is None and serial is None:
            return self.reset()
        if year is None or serial is None:
            raise ValueError("year and serial must be supplied together")
        return self.set_parts(year, serial)

    def set(self, value):
        """Validate and store a complete receipt number."""
        normalized = str(value or "").strip().upper()
        match = self._PATTERN.fullmatch(normalized)
        if match is None:
            raise ValueError("receipt number must use PREFIX-YYYY-NNNNNN format")
        self.prefix = match.group("prefix")
        self.value = normalized
        return self

    def set_parts(self, year, serial):
        """Construct the number from a valid year and positive serial."""
        try:
            year, serial = int(year), int(serial)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("year and serial must be integers") from exc
        if not 1 <= year <= 9999:
            raise ValueError("year must be between 1 and 9999")
        if serial < 1:
            raise ValueError("serial must be positive")
        self.value = f"{self.prefix}-{year:04d}-{serial:06d}"
        return self

    def get(self):
        """Return the number, or None when this object is unset."""
        return self.value

    def update(self, value=None, *, year=None, serial=None):
        """Update from a complete number or component pair."""
        if value is not None:
            return self.set(value)
        if year is None and serial is None:
            return self
        if year is None or serial is None:
            raise ValueError("year and serial must be supplied together")
        return self.set_parts(year, serial)

    def reset(self):
        """Clear the number while preserving its configured prefix."""
        self.value = None
        return self

    @property
    def year(self):
        match = self._PATTERN.fullmatch(self.value) if self.value else None
        return int(match.group("year")) if match else None

    @property
    def serial(self):
        match = self._PATTERN.fullmatch(self.value) if self.value else None
        return int(match.group("serial")) if match else None

    def to_dict(self):
        """Return the number and its parsed components as a dictionary."""
        return {
            "receipt_no": self.value,
            "prefix": self.prefix,
            "year": self.year,
            "serial": self.serial,
        }

    def copy(self):
        """Return an independent copy of this value object."""
        return self.__class__(self.value, prefix=self.prefix)

    def __str__(self):
        return self.value or ""

    def __bool__(self):
        return self.value is not None

    def __eq__(self, other):
        if isinstance(other, receipt_no):
            return self.value == other.value
        if other is None:
            return self.value is None
        return self.value == str(other).strip().upper()

    def __repr__(self):
        return f"receipt_no({self.value!r})"


def issue_bir_receipt(*, business_tin, business_type, customer_name, items,
                      document_type="SALES_INVOICE", customer_tin=None,
                      customer_address="", customer_business_style="",
                      business_name="", business_address="", rdo_code="",
                      payment_method="CASH", customer_id=None, payment_amount=None,
                      created_by="System", ip=None,
                      database="users.db"):
    """Issue an invoice and link its charge/payment to customer A/R when supplied."""
    initialize_receipt_ledger(database)
    if not _RECEIPT_TIN_PATTERN.fullmatch(str(business_tin or "")):
        raise ValueError("business_tin must use XXX-XXX-XXX-XXX format")
    document_type = str(document_type).upper()
    if document_type not in {"SALES_INVOICE", "SERVICE_INVOICE", "CREDIT_MEMO", "DEBIT_MEMO"}:
        raise ValueError("Invalid document_type")
    customer_name = str(customer_name or "").strip()
    if not customer_name:
        raise ValueError("customer_name is required")
    business_type = str(business_type).upper()
    tax = calculate_receipt_tax(
        sum((_receipt_decimal(item.get("qty", 0), "qty") *
             _receipt_decimal(item.get("unit_price", 0), "unit_price") -
             _receipt_decimal(item.get("discount", 0), "discount")
             for item in items), Decimal("0.00")), business_type
    )
    normalized_items = []
    for item in items:
        qty = _receipt_decimal(item.get("qty", 0), "qty")
        price = _receipt_decimal(item.get("unit_price", 0), "unit_price")
        discount = _receipt_decimal(item.get("discount", 0), "discount")
        if qty <= 0 or price < 0 or discount < 0:
            raise ValueError("items require qty > 0 and non-negative price/discount")
        normalized_items.append({
            "description": str(item.get("description", "")).strip(),
            "qty": str(qty), "unit_price": str(price), "discount": str(discount),
            "amount": str((qty * price - discount).quantize(_RECEIPT_CENT, rounding=ROUND_HALF_UP)),
        })
    if not normalized_items:
        raise ValueError("at least one item is required")
    if (customer_tin is None and tax["total_amount"] >= Decimal("500")):
        # B2C may proceed; the missing-TIN condition is retained for audit/UI warning.
        customer_tin_warning = True
    else:
        customer_tin_warning = False
    issued = datetime.now().astimezone().isoformat(timespec="seconds")
    year = datetime.now().year
    payment_method = str(payment_method).upper()
    if payment_method not in {"CASH", "GCASH", "MAYA", "QR PH", "BANK_TRANSFER", "CARD", "CHECK"}:
        raise ValueError("Invalid payment_method")
    linked_customer_id = str(customer_id or "").strip()
    linked_payment = (
        tax["total_amount"] if payment_amount is None
        else _receipt_decimal(payment_amount, "payment_amount")
    )
    if linked_customer_id and (linked_payment < 0 or linked_payment > tax["total_amount"]):
        raise ValueError("payment_amount must be between zero and the invoice total")

    with sqlite3.connect(database, timeout=30, isolation_level=None) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("INSERT OR IGNORE INTO receipt_sequences(year, next_number) VALUES (?, 1)", (year,))
            serial = conn.execute("SELECT next_number FROM receipt_sequences WHERE year=?", (year,)).fetchone()[0]
            receipt_no = f"INV-{year}-{serial:06d}"
            conn.execute("UPDATE receipt_sequences SET next_number=? WHERE year=?", (serial + 1, year))
            payload_obj = {
                "receipt_no": receipt_no, "document_type": document_type,
                "rdo_code": str(rdo_code), "business_tin": str(business_tin),
                "business_name": str(business_name), "business_address": str(business_address),
                "business_type": business_type, "customer_name": customer_name,
                "customer_tin": customer_tin, "customer_address": customer_address,
                "customer_business_style": customer_business_style, "issue_date": issued,
                "items": normalized_items,
                **{key: str(value) for key, value in tax.items()},
                "payment_method": payment_method, "status": "ISSUED",
                "created_by": str(created_by), "customer_tin_warning": customer_tin_warning,
            }
            payload = json.dumps(payload_obj, sort_keys=True, separators=(",", ":"))
            digest = hashlib.sha256(
                f"{receipt_no}{tax['total_amount']}{issued}{business_tin}".encode("utf-8")
            ).hexdigest()
            cursor = conn.execute(
                """INSERT INTO bir_receipts
                (receipt_no, document_type, business_tin, business_type, issue_date,
                 customer_name, customer_tin, total_amount, payload, receipt_hash, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (receipt_no, document_type, business_tin, business_type, issued,
                 customer_name, customer_tin, str(tax["total_amount"]), payload, digest, str(created_by)),
            )
            conn.execute(
                "INSERT INTO audit_logs(receipt_id,who,event_time,ip,action,detail) VALUES(?,?,?,?,?,?)",
                (
                    cursor.lastrowid,
                    str(created_by),
                    issued,
                    ip,
                    "ISSUE_RECEIPT",
                    f"Issued {document_type.replace('_', ' ').title()} {receipt_no} for {customer_name}; "
                    f"payment: {payment_method}; total: PHP {tax['total_amount']:.2f}",
                ),
            )
            conn.commit()
            payload_obj["id"] = cursor.lastrowid
            payload_obj["hash"] = digest
            if linked_customer_id:
                payload_obj["accounts_receivable"] = post_charge_to_accounts_receivable(
                    charge_id=receipt_no,
                    customer_id=linked_customer_id,
                    charge_amount=tax["total_amount"],
                    payment_amount=linked_payment,
                    payment_method=payment_method if linked_payment > 0 else None,
                    reference=receipt_no if linked_payment > 0 else None,
                    database=database,
                )
            return payload_obj
        except Exception:
            conn.rollback()
            raise


def save_bir_receipt_json(receipt, filepath):
    """Save an issued receipt payload as a UTF-8 JSON file.

    This exports the application's receipt data only; it does not certify
    compliance with BIR's 2026 e-invoicing schema or registration rules.
    Verify the applicable official requirements before filing or transmission.
    """
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be a dictionary")
    if not receipt.get("receipt_no") or not receipt.get("issue_date"):
        raise ValueError("receipt_no and issue_date are required")
    if not isinstance(receipt.get("items"), list) or not receipt["items"]:
        raise ValueError("receipt must contain a non-empty items list")
    if not filepath:
        raise ValueError("filepath is required")

    destination = os.fspath(filepath)
    with open(destination, "w", encoding="utf-8", newline="\n") as output:
        json.dump(receipt, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")
    return destination


def save_bir_receipt_pdf(receipt, filepath, *, registration=None):
    """Save a readable A4 PDF copy of a receipt.

    The PDF is an electronic copy only. Taxpayer approval, permit details,
    and the official 2026 BIR transmission/e-invoice configuration must be
    supplied and verified separately.
    """
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be a dictionary")
    if not receipt.get("receipt_no") or not receipt.get("issue_date"):
        raise ValueError("receipt_no and issue_date are required")
    if not filepath:
        raise ValueError("filepath is required")

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise RuntimeError("PDF receipts require the optional 'reportlab' package") from exc

    destination = os.fspath(filepath)
    os.makedirs(os.path.dirname(os.path.abspath(destination)), exist_ok=True)
    registration = registration or {}
    styles = getSampleStyleSheet()

    def value(key, default=""):
        item = receipt.get(key)
        return "" if item is None else str(item)

    def money(key):
        return f"PHP {_receipt_decimal(receipt.get(key, 0)):,.2f}"

    document_type = value("document_type", "SALES_INVOICE").replace("_", " ").upper()
    story = [
        Paragraph("FAL SYSTEM - ELECTRONIC RECEIPT", styles["Title"]),
        Paragraph(document_type, styles["Heading2"]),
        Spacer(1, 3 * mm),
    ]

    header_rows = [
        ("Business", value("business_name") or "-"),
        ("Address", value("business_address") or "-"),
        ("TIN", value("business_tin") or "-"),
        ("RDO", value("rdo_code") or "-"),
        ("Invoice/Receipt No.", value("receipt_no")),
        ("Date / Time", value("issue_date")),
        ("Customer", value("customer_name") or "-"),
        ("Customer TIN", value("customer_tin") or "Not provided"),
        ("Customer Address", value("customer_address") or "-"),
        ("Customer Business Style", value("customer_business_style") or "-"),
        ("Payment Method", value("payment_method")),
        ("Cashier", value("created_by") or "-"),
        ("Status", value("status", "ISSUED")),
    ]
    for label, key in (
        ("BIR Authority/Permit", "authority_number"),
        ("Authority Date", "authority_date"),
        ("Accreditation No.", "accreditation_number"),
        ("Machine/Serial No.", "machine_serial_number"),
        ("POS Software", "software_name"),
    ):
        header_rows.append((label, str(registration.get(key, "") or "Not provided")))

    header_table = Table([[Paragraph(str(a), styles["BodyText"]),
                           Paragraph(str(b).replace("&", "&amp;"), styles["BodyText"])]
                          for a, b in header_rows], colWidths=[42 * mm, 118 * mm])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F2F2F2")),
    ]))
    story.extend((header_table, Spacer(1, 4 * mm)))

    item_rows = [["Description", "Qty", "Unit Price", "Discount", "Amount"]]
    for item in receipt.get("items", ()):
        item_rows.append([
            str(item.get("description", "Item")),
            str(item.get("qty", "0")),
            f"{_receipt_decimal(item.get('unit_price', 0)):,.2f}",
            f"{_receipt_decimal(item.get('discount', 0)):,.2f}",
            f"{_receipt_decimal(item.get('amount', 0)):,.2f}",
        ])
    item_table = Table(item_rows, repeatRows=1, colWidths=[70 * mm, 15 * mm, 25 * mm, 25 * mm, 25 * mm])
    item_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ]))
    story.extend((item_table, Spacer(1, 4 * mm)))

    totals = [
        ("VATable sales", money("vatable_sales")),
        ("VAT-exempt sales", money("vat_exempt_sales")),
        ("Zero-rated sales", money("zero_rated_sales")),
        ("VAT amount", money("vat_amount")),
        ("Percentage tax", money("percentage_tax")),
        ("TOTAL", money("total_amount")),
    ]
    total_table = Table(totals, colWidths=[125 * mm, 35 * mm])
    total_table.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
    ]))
    story.extend((total_table, Spacer(1, 4 * mm)))

    if receipt.get("customer_tin_warning"):
        story.append(Paragraph("Customer TIN not provided; applicability must be verified.", styles["BodyText"]))
    if receipt.get("void_reason"):
        story.append(Paragraph(f"VOIDED: {receipt.get('void_reason')}", styles["BodyText"]))
    if receipt.get("hash"):
        story.append(Paragraph(f"Integrity hash (SHA-256): {receipt['hash']}", styles["BodyText"]))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("This is an electronic receipt copy. Final filing, transmission, and permit/registration requirements remain subject to the applicable BIR authorization.", styles["BodyText"]))

    document = SimpleDocTemplate(destination, pagesize=A4,
                                 leftMargin=20 * mm, rightMargin=20 * mm,
                                 topMargin=15 * mm, bottomMargin=15 * mm,
                                 title=f"Receipt {value('receipt_no')}")
    document.build(story)
    return destination


def save_bir_receipt_package(receipt, folder=None, *, registration=None):
    """Automatically save one issued receipt as JSON and PDF."""
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be a dictionary")
    receipt_no = str(receipt.get("receipt_no") or "receipt").strip()
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", receipt_no).strip("._") or "receipt"
    destination_folder = os.path.abspath(folder or os.path.join(os.path.dirname(__file__), "save receipt"))
    os.makedirs(destination_folder, exist_ok=True)
    json_path = os.path.join(destination_folder, safe_name + ".json")
    pdf_path = os.path.join(destination_folder, safe_name + ".pdf")
    save_bir_receipt_json(receipt, json_path)
    save_bir_receipt_pdf(receipt, pdf_path, registration=registration)
    return {"folder": destination_folder, "json": json_path, "pdf": pdf_path}


def format_bir_receipt(receipt, *, registration=None,
                       copy_label="CUSTOMER'S COPY", width=42):
    """Format a saved invoice payload for a receipt printer.

    ``registration`` may supply authority_number, authority_date,
    accreditation_number, machine_serial_number, and software_name. Confirm
    current BIR requirements and use the taxpayer's actual approved details;
    this layout helper does not itself certify compliance.
    """
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be a dictionary")
    registration = registration or {}
    width = max(30, int(width))

    def text(value):
        return str(value).strip() if value is not None else ""

    def money(value):
        return f"{_receipt_decimal(value):,.2f}"

    def add_field(lines, label, value):
        value = text(value)
        if value:
            lines.append(f"{label}: {value}")

    lines = []
    add_field(lines, "BUSINESS", receipt.get("business_name"))
    add_field(lines, "Address", receipt.get("business_address"))
    add_field(lines, "TIN", receipt.get("business_tin"))
    add_field(lines, "RDO", receipt.get("rdo_code"))
    for label, key in (
        ("BIR authority / permit", "authority_number"),
        ("Authority date", "authority_date"),
        ("Accreditation no.", "accreditation_number"),
        ("Machine / serial no.", "machine_serial_number"),
        ("POS software", "software_name"),
    ):
        add_field(lines, label, registration.get(key))

    document_type = text(receipt.get("document_type", "SALES_INVOICE")).upper()
    titles = {
        "SALES_INVOICE": "SALES INVOICE",
        "SERVICE_INVOICE": "SERVICE INVOICE",
        "CREDIT_MEMO": "CREDIT MEMO",
        "DEBIT_MEMO": "DEBIT MEMO",
    }
    lines.extend(("=" * width, titles.get(document_type, document_type), "=" * width))
    add_field(lines, "Invoice no.", receipt.get("receipt_no"))
    add_field(lines, "Date / time", receipt.get("issue_date"))
    add_field(lines, "Customer", receipt.get("customer_name"))
    add_field(lines, "Customer TIN", receipt.get("customer_tin"))
    add_field(lines, "Customer address", receipt.get("customer_address"))
    add_field(lines, "Business style", receipt.get("customer_business_style"))

    lines.extend(("-" * width, "ITEM / DESCRIPTION", "QTY     UNIT PRICE       AMOUNT", "-" * width))
    for item in receipt.get("items", ()):
        description = text(item.get("description")) or "Item"
        lines.append(description)
        qty = text(item.get("qty", "0"))
        unit_price = money(item.get("unit_price", 0))
        amount = money(item.get("amount", 0))
        lines.append(f"{qty:>6}  {unit_price:>12}  {amount:>12}")
        discount = _receipt_decimal(item.get("discount", 0), "discount")
        if discount:
            lines.append(f"  Discount: {money(discount)}")

    lines.append("-" * width)
    for label, key in (
        ("VATable sales", "vatable_sales"),
        ("VAT-exempt sales", "vat_exempt_sales"),
        ("Zero-rated sales", "zero_rated_sales"),
        ("VAT amount", "vat_amount"),
        ("Percentage tax", "percentage_tax"),
    ):
        lines.append(f"{label:<24}{money(receipt.get(key, 0)):>{width - 24}}")
    lines.append(f"TOTAL: {money(receipt.get('total_amount', 0))}")
    add_field(lines, "Payment", receipt.get("payment_method"))
    add_field(lines, "Cashier", receipt.get("created_by"))
    if receipt.get("customer_tin_warning"):
        lines.append("Customer TIN not provided; verify applicability.")
    lines.extend(("=" * width, text(copy_label) or "CUSTOMER'S COPY", ""))
    return "\n".join(lines)


def verify_bir_receipt(receipt_id, database="users.db"):
    """Return whether the stored receipt digest matches its source fields."""
    with sqlite3.connect(database) as conn:
        row = conn.execute(
            "SELECT receipt_no,total_amount,issue_date,business_tin,receipt_hash FROM bir_receipts WHERE id=?",
            (receipt_id,),
        ).fetchone()
    if row is None:
        return {"exists": False, "valid": False}
    receipt_no, total, issued, tin, saved_hash = row
    actual = hashlib.sha256(f"{receipt_no}{total}{issued}{tin}".encode("utf-8")).hexdigest()
    return {"exists": True, "valid": actual == saved_hash, "hash": saved_hash}


def void_bir_receipt(receipt_id, reason, admin_pin, *, actor="Admin", ip=None,
                     database="users.db"):
    """Void without deleting the original; requires configured BIR_VOID_PIN."""
    reason = str(reason or "").strip()
    configured_pin = os.environ.get("BIR_VOID_PIN", "")
    if not reason:
        raise ValueError("A void reason is required")
    if not configured_pin or not admin_pin or not hashlib.sha256(str(admin_pin).encode()).digest() == hashlib.sha256(configured_pin.encode()).digest():
        raise PermissionError("Invalid or unconfigured admin PIN")
    initialize_receipt_ledger(database)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    with sqlite3.connect(database, timeout=30, isolation_level=None) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT status FROM bir_receipts WHERE id=?", (receipt_id,)).fetchone()
            if row is None:
                raise KeyError("Receipt not found")
            if row[0] != "ISSUED":
                raise ValueError("Only an issued receipt can be voided")
            conn.execute("UPDATE bir_receipts SET status='VOIDED', void_reason=? WHERE id=?", (reason, receipt_id))
            conn.execute(
                "INSERT INTO audit_logs(receipt_id,who,event_time,ip,action,detail) VALUES(?,?,?,?,?,?)",
                (
                    receipt_id,
                    str(actor),
                    now,
                    ip,
                    "VOID_RECEIPT",
                    f"Voided receipt ID {receipt_id}. Reason: {reason}",
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise


if __name__ == "__main__":
    init_db()

    
    root = root().initialize()
    app = AuthSystem(root)

    class shortcut:
        """Find and invoke buttons assigned to a function-key shortcut."""

        def __init__(self, window):
            self.window = window

        def find_button(self, parent, key):
            """Invoke the first matching button in the widget hierarchy."""
            for widget in parent.winfo_children():
                try:
                    label = str(widget.cget("text")).strip().upper()
                    is_button = hasattr(widget, "invoke")
                except Exception:
                    label, is_button = "", False
                if is_button and label.startswith(key) and (
                    len(label) == len(key) or not label[len(key)].isalnum()
                ):
                    widget.invoke()
                    return True
                if self.find_button(widget, key):
                    return True
            return False

        def invoke(self, key):
            """Invoke a matching button and stop Tk event propagation."""
            return "break" if self.find_button(self.window, str(key).upper()) else None

    function_shortcuts = shortcut(root)

    def show_sales_transaction_history(_event=None):
        """Show every recorded sales receipt in a window."""
        history = tk.Toplevel(root)
        history.title("Sales Transaction History")
        history.geometry("900x500")
        columns = ("receipt_no", "issue_date", "customer", "total", "status", "cashier")
        tree = ttk.Treeview(history, columns=columns, show="headings")
        headings = ("Receipt No.", "Date / Time", "Customer", "Total", "Status", "Cashier")
        widths = (140, 180, 190, 110, 100, 140)
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, anchor="w")
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        try:
            initialize_receipt_ledger("users.db")
            with sqlite3.connect("users.db") as conn:
                rows = conn.execute(
                    """SELECT receipt_no, issue_date, customer_name, total_amount,
                              status, created_by
                       FROM bir_receipts
                       ORDER BY issue_date DESC, id DESC"""
                ).fetchall()
            for row in rows:
                tree.insert("", tk.END, values=(
                    row[0], row[1], row[2] or "—", f"{float(row[3] or 0):,.2f}",
                    row[4], row[5] or "—",
                ))
        except (sqlite3.Error, ValueError, TypeError) as exc:
            messagebox.showerror("Sales Transaction History", str(exc), parent=history)

        tk.Button(history, text="Close", command=history.destroy).pack(pady=(0, 10))
        return "break"

    root.bind_all("<F9>", show_sales_transaction_history)

    def save_receipt_as_json_and_pdf(receipt, receipt_text):
        """Save a printed receipt as JSON and a printable PDF."""
        import json

        receipt_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "receipts")
        os.makedirs(receipt_dir, exist_ok=True)
        if isinstance(receipt, dict):
            receipt_number = receipt.get("receipt_number") or receipt.get("id") or "receipt"
        else:
            receipt_number = getattr(receipt, "receipt_number", None) or getattr(receipt, "id", None) or "receipt"
        safe_number = "".join(
            character if character.isalnum() or character in "-_" else "_"
            for character in str(receipt_number)
        )[:80] or "receipt"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        base_path = os.path.join(receipt_dir, f"{safe_number}_{timestamp}")

        with open(base_path + ".json", "w", encoding="utf-8") as output:
            json.dump(receipt, output, ensure_ascii=False, indent=2, default=str)

        # Build a simple multipage PDF using only the Python standard library.
        lines = []
        for line in str(receipt_text).splitlines() or [""]:
            while len(line) > 90:
                lines.append(line[:90])
                line = line[90:]
            lines.append(line)
        pages = [lines[index:index + 52] for index in range(0, len(lines), 52)] or [[""]]

        def pdf_text(value):
            encoded = value.encode("cp1252", errors="replace")
            return encoded.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

        objects = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
        page_ids = []
        for page_lines in pages:
            page_id = len(objects) + 1
            content_id = page_id + 1
            page_ids.append(page_id)
            commands = [b"BT /F1 10 Tf 40 752 Td 14 TL"]
            for index, line in enumerate(page_lines):
                if index:
                    commands.append(b"T*")
                commands.append(b"(" + pdf_text(line) + b") Tj")
            commands.append(b"ET")
            stream = b"\n".join(commands)
            objects.append(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode("ascii")
            )
            objects.append(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream")
        objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objects[1] = (
            b"<< /Type /Pages /Kids ["
            + b" ".join(f"{page_id} 0 R".encode("ascii") for page_id in page_ids)
            + b"] /Count " + str(len(page_ids)).encode("ascii") + b" >>"
        )

        pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for object_id, body in enumerate(objects, start=1):
            offsets.append(len(pdf))
            pdf.extend(f"{object_id} 0 obj\n".encode("ascii") + body + b"\nendobj\n")
        xref_offset = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
        )
        with open(base_path + ".pdf", "wb") as output:
            output.write(pdf)
        return base_path

    def print_receipt_with_drawer(receipt, printer_name=None):
        """Print a receipt to an ESC/POS printer, then pulse its cash drawer."""
        if platform.system() != "Windows":
            raise OSError("Raw receipt printing is supported only on Windows.")
        try:
            import win32print
        except ImportError as exc:
            raise RuntimeError("Receipt printing requires pywin32.") from exc

        printer_name = printer_name or win32print.GetDefaultPrinter()
        receipt_text = format_bir_receipt(receipt)
        # ESC/POS drawer kick (pin 2); printer and drawer must support this command.
        payload = (receipt_text + "\n\n").encode("cp437", errors="replace")
        payload += b"\x1b\x70\x00\x19\xfa"

        handle = win32print.OpenPrinter(printer_name)
        try:
            job_id = win32print.StartDocPrinter(
                handle, 1, ("Receipt", None, "RAW")
            )
            try:
                win32print.StartPagePrinter(handle)
                win32print.WritePrinter(handle, payload)
                win32print.EndPagePrinter(handle)
            except Exception:
                win32print.AbortPrinter(handle)
                raise
            finally:
                win32print.EndDocPrinter(handle)
            save_receipt_as_json_and_pdf(receipt, receipt_text)
            return job_id
        finally:
            win32print.ClosePrinter(handle)

    root.print_receipt_with_drawer = print_receipt_with_drawer

    def log_audit_activity(action, detail, receipt_id=None):
        """Record a detailed, append-only audit entry for the current user."""
        actor = "Unknown user"
        for source in (app, root):
            for attribute in ("current_user", "logged_in_user", "username", "user_name"):
                value = getattr(source, attribute, None)
                if isinstance(value, str) and value.strip():
                    actor = value.strip()
                    break
                if isinstance(value, dict):
                    value = value.get("username") or value.get("name") or value.get("employee_id")
                    if value:
                        actor = str(value).strip()
                        break
            if actor != "Unknown user":
                break

        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with sqlite3.connect("users.db", timeout=30) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("""CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_id INTEGER,
                who TEXT NOT NULL,
                event_time TEXT NOT NULL,
                ip TEXT,
                action TEXT NOT NULL,
                detail TEXT,
                FOREIGN KEY(receipt_id) REFERENCES bir_receipts(id)
            )""")
            connection.execute(
                "INSERT INTO audit_logs(receipt_id,who,event_time,ip,action,detail) VALUES(?,?,?,?,?,?)",
                (receipt_id, actor, now, None, str(action).strip().upper(), str(detail).strip()),
            )

    CUSTOMER_ACCOUNT_PAYMENT_METHODS = frozenset({
        "CASH", "GCASH", "MAYA", "QR PH", "BANK_TRANSFER", "CARD", "CHECK"
    })

    def post_charge_to_accounts_receivable(
        charge_id, customer_id, charge_amount, payment_amount=0,
        payment_method=None, reference=None, database="users.db",
        transaction_date=None,
    ):
        """Record a charge in A/R and optionally apply a traceable payment."""
        charge_id = str(charge_id or "").strip()
        customer_id = str(customer_id or "").strip()
        if not charge_id or not customer_id:
            raise ValueError("charge_id and customer_id are required")
        charge = _receipt_decimal(charge_amount, "charge_amount")
        payment = _receipt_decimal(payment_amount, "payment_amount")
        if charge <= 0 or payment < 0 or payment > charge:
            raise ValueError("charge must be positive and payment must be between zero and charge")

        method = str(payment_method or "").strip().upper()
        reference = str(reference or "").strip()
        if payment > 0 and (method not in CUSTOMER_ACCOUNT_PAYMENT_METHODS or not reference):
            raise ValueError("a valid payment method and unique payment reference are required")
        if payment == 0:
            method = None

        if transaction_date:
            try:
                now = datetime.fromisoformat(str(transaction_date).strip()).isoformat(timespec="seconds")
            except ValueError as exc:
                raise ValueError("transaction_date must be a valid ISO date or datetime") from exc
        else:
            now = datetime.now().astimezone().isoformat(timespec="seconds")
        with sqlite3.connect(database, timeout=30, isolation_level=None) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("""CREATE TABLE IF NOT EXISTS accounts_receivable (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                charge_id TEXT NOT NULL UNIQUE,
                customer_id TEXT NOT NULL,
                charge_amount TEXT NOT NULL,
                paid_amount TEXT NOT NULL DEFAULT '0.00',
                balance TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('OPEN','PARTIAL','PAID')),
                created_at TEXT NOT NULL
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS payment_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receivable_id INTEGER NOT NULL,
                reference TEXT NOT NULL UNIQUE,
                payment_method TEXT NOT NULL,
                amount TEXT NOT NULL,
                paid_at TEXT NOT NULL,
                FOREIGN KEY(receivable_id) REFERENCES accounts_receivable(id)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS customer_records (
                customer_id TEXT PRIMARY KEY,
                total_charge_amount TEXT NOT NULL DEFAULT '0.00',
                total_paid_amount TEXT NOT NULL DEFAULT '0.00',
                outstanding_balance TEXT NOT NULL DEFAULT '0.00',
                last_payment_method TEXT,
                updated_at TEXT NOT NULL
            )""")
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT id, customer_id, charge_amount, paid_amount FROM accounts_receivable WHERE charge_id=?",
                    (charge_id,),
                ).fetchone()
                if row is None:
                    cursor = conn.execute(
                        """INSERT INTO accounts_receivable
                        (charge_id, customer_id, charge_amount, paid_amount, balance, status, created_at)
                        VALUES (?, ?, ?, '0.00', ?, 'OPEN', ?)""",
                        (charge_id, customer_id, str(charge), str(charge), now),
                    )
                    receivable_id, saved_customer, saved_charge, saved_paid = (
                        cursor.lastrowid, customer_id, str(charge), "0.00"
                    )
                else:
                    receivable_id, saved_customer, saved_charge, saved_paid = row
                    if saved_customer != customer_id or _receipt_decimal(saved_charge) != charge:
                        raise ValueError("charge_id already exists with different charge details")

                if payment > 0:
                    previous = conn.execute(
                        "SELECT receivable_id, payment_method, amount FROM payment_transactions WHERE reference=?",
                        (reference,),
                    ).fetchone()
                    if previous:
                        if (previous[0] != receivable_id or previous[1] != method
                                or _receipt_decimal(previous[2]) != payment):
                            raise ValueError("payment reference already exists with different details")
                    else:
                        new_paid = _receipt_decimal(saved_paid) + payment
                        if new_paid > charge:
                            raise ValueError("payment would exceed the outstanding receivable balance")
                        balance = charge - new_paid
                        status = "PAID" if balance == 0 else "PARTIAL"
                        conn.execute(
                            "INSERT INTO payment_transactions(receivable_id,reference,payment_method,amount,paid_at) VALUES(?,?,?,?,?)",
                            (receivable_id, reference, method, str(payment), now),
                        )
                        conn.execute(
                            "UPDATE accounts_receivable SET paid_amount=?, balance=?, status=? WHERE id=?",
                            (str(new_paid), str(balance), status, receivable_id),
                        )

                current = conn.execute(
                    "SELECT charge_amount, paid_amount, balance, status FROM accounts_receivable WHERE id=?",
                    (receivable_id,),
                ).fetchone()
                customer_charges = conn.execute(
                    "SELECT charge_amount, paid_amount, balance FROM accounts_receivable WHERE customer_id=?",
                    (customer_id,),
                ).fetchall()
                total_charged = sum(
                    (_receipt_decimal(item[0]) for item in customer_charges), Decimal("0.00")
                )
                total_paid = sum(
                    (_receipt_decimal(item[1]) for item in customer_charges), Decimal("0.00")
                )
                total_balance = sum(
                    (_receipt_decimal(item[2]) for item in customer_charges), Decimal("0.00")
                )
                last_payment = conn.execute(
                    """SELECT p.payment_method FROM payment_transactions p
                    JOIN accounts_receivable a ON a.id=p.receivable_id
                    WHERE a.customer_id=? ORDER BY p.paid_at DESC, p.id DESC LIMIT 1""",
                    (customer_id,),
                ).fetchone()
                conn.execute(
                    """INSERT INTO customer_records
                    (customer_id, total_charge_amount, total_paid_amount, outstanding_balance,
                     last_payment_method, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(customer_id) DO UPDATE SET
                        total_charge_amount=excluded.total_charge_amount,
                        total_paid_amount=excluded.total_paid_amount,
                        outstanding_balance=excluded.outstanding_balance,
                        last_payment_method=excluded.last_payment_method,
                        updated_at=excluded.updated_at""",
                    (customer_id, str(total_charged), str(total_paid), str(total_balance),
                     last_payment[0] if last_payment else None, now),
                )
                conn.commit()
                return {
                    "receivable_id": receivable_id,
                    "charge_id": charge_id,
                    "charge_amount": current[0],
                    "paid_amount": current[1],
                    "balance": current[2],
                    "status": current[3],
                    "payment_method": method,
                    "payment_reference": reference or None,
                }
            except Exception:
                conn.rollback()
                raise

    def post_payment_to_accounts_receivable(
        charge_id, customer_id, payment_amount, payment_method, reference,
        database="users.db", transaction_date=None,
    ):
        """Apply a payment to an existing charge and refresh its customer record."""
        charge_id = str(charge_id or "").strip()
        customer_id = str(customer_id or "").strip()
        if not charge_id or not customer_id:
            raise ValueError("charge_id and customer_id are required")
        with sqlite3.connect(database, timeout=30) as conn:
            row = conn.execute(
                "SELECT customer_id, charge_amount FROM accounts_receivable WHERE charge_id=?",
                (charge_id,),
            ).fetchone()
        if row is None:
            raise ValueError("charge_id was not found in accounts receivable")
        if row[0] != customer_id:
            raise ValueError("charge_id does not belong to this customer")
        return post_charge_to_accounts_receivable(
            charge_id=charge_id,
            customer_id=customer_id,
            charge_amount=row[1],
            payment_amount=payment_amount,
            payment_method=payment_method,
            reference=reference,
            database=database,
            transaction_date=transaction_date,
        )

    def get_customer_account_record(customer_id, database="users.db"):
        """Return a customer's A/R summary and linked payment history."""
        customer_id = str(customer_id or "").strip()
        if not customer_id:
            raise ValueError("customer_id is required")
        with sqlite3.connect(database, timeout=30) as conn:
            tables = {
                row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if "customer_records" not in tables:
                return None
            row = conn.execute(
                """SELECT customer_id, total_charge_amount, total_paid_amount,
                          outstanding_balance, last_payment_method, updated_at
                   FROM customer_records WHERE customer_id=?""",
                (customer_id,),
            ).fetchone()
            if row is None:
                return None
            payments = []
            if {"accounts_receivable", "payment_transactions"}.issubset(tables):
                payments = [
                    {
                        "charge_id": item[0], "payment_method": item[1],
                        "reference": item[2], "amount": item[3], "paid_at": item[4],
                    }
                    for item in conn.execute(
                        """SELECT a.charge_id, p.payment_method, p.reference, p.amount, p.paid_at
                           FROM payment_transactions p
                           JOIN accounts_receivable a ON a.id=p.receivable_id
                           WHERE a.customer_id=? ORDER BY p.paid_at, p.id""",
                        (customer_id,),
                    )
                ]
        return {
            "customer_id": row[0], "total_charge_amount": row[1],
            "total_paid_amount": row[2], "outstanding_balance": row[3],
            "last_payment_method": row[4], "updated_at": row[5],
            "payment_history": payments,
        }

    def record_pos_customer_transaction(transaction, database="users.db"):
        """Send a POS charge or payment into A/R and refresh the customer record.

        Charge transactions include charge_amount; payment-only transactions
        reference an existing charge and include payment_amount.
        """
        if not isinstance(transaction, dict):
            raise TypeError("transaction must be a dictionary")
        required = ("charge_id", "customer_id")
        missing = [key for key in required if not transaction.get(key)]
        if missing:
            raise ValueError("POS transaction requires charge_id and customer_id")

        payment_amount = transaction.get("payment_amount", 0)
        if transaction.get("charge_amount") is not None:
            result = post_charge_to_accounts_receivable(
                charge_id=transaction["charge_id"],
                customer_id=transaction["customer_id"],
                charge_amount=transaction["charge_amount"],
                payment_amount=payment_amount,
                payment_method=transaction.get("payment_method"),
                reference=transaction.get("reference"),
                database=database,
                transaction_date=transaction.get("transaction_date"),
            )
            # Keep the local Accounts Receivable window in sync with every POS charge.
            with sqlite3.connect("accounts_receivable.db", timeout=30) as conn:
                conn.execute("""CREATE TABLE IF NOT EXISTS accounts_receivable (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT,
                    contact_number TEXT,
                    receipt_number TEXT,
                    item_credited TEXT,
                    transaction_date TEXT,
                    customer_id TEXT
                )""")
                columns = {
                    row[1] for row in conn.execute(
                        "PRAGMA table_info(accounts_receivable)"
                    )
                }
                for column in ("transaction_date", "customer_id"):
                    if column not in columns:
                        conn.execute(
                            f"ALTER TABLE accounts_receivable ADD COLUMN {column} TEXT"
                        )

                customer_id = str(transaction["customer_id"]).strip()
                charge_id = str(transaction["charge_id"]).strip()
                profile = conn.execute(
                    "SELECT name, contact_number FROM customer_profiles WHERE customer_id=?",
                    (customer_id,),
                ).fetchone() if conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='customer_profiles'"
                ).fetchone() else None
                name = (transaction.get("customer_name") or transaction.get("name")
                        or (profile[0] if profile else customer_id))
                contact = (transaction.get("contact_number") or transaction.get("contact")
                           or (profile[1] if profile else ""))
                existing = conn.execute(
                    "SELECT id FROM accounts_receivable WHERE receipt_number=? AND customer_id=? ORDER BY id DESC LIMIT 1",
                    (charge_id, customer_id),
                ).fetchone()
                local_values = (
                    name, contact, charge_id, transaction.get("item_credited")
                    or transaction.get("item") or "",
                    transaction.get("transaction_date") or datetime.now().date().isoformat(),
                    customer_id,
                )
                if existing:
                    conn.execute(
                        """UPDATE accounts_receivable SET customer_name=?, contact_number=?,
                           receipt_number=?, item_credited=?, transaction_date=?, customer_id=?
                           WHERE id=?""",
                        (*local_values, existing[0]),
                    )
                else:
                    conn.execute(
                        """INSERT INTO accounts_receivable
                           (customer_name, contact_number, receipt_number, item_credited,
                            transaction_date, customer_id) VALUES (?, ?, ?, ?, ?, ?)""",
                        local_values,
                    )
            return result
        if "payment_amount" not in transaction:
            raise ValueError("POS transaction requires charge_amount or payment_amount")
        return post_payment_to_accounts_receivable(
            charge_id=transaction["charge_id"],
            customer_id=transaction["customer_id"],
            payment_amount=payment_amount,
            payment_method=transaction.get("payment_method"),
            reference=transaction.get("reference"),
            database=database,
            transaction_date=transaction.get("transaction_date"),
        )

    def initialize_customer_account_module(database="users.db"):
        """Prepare the customer A/R ledger so POS charges and payments can be recorded."""
        with sqlite3.connect(database, timeout=30) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("""CREATE TABLE IF NOT EXISTS accounts_receivable (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                charge_id TEXT NOT NULL UNIQUE,
                customer_id TEXT NOT NULL,
                charge_amount TEXT NOT NULL,
                paid_amount TEXT NOT NULL DEFAULT '0.00',
                balance TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('OPEN','PARTIAL','PAID')),
                created_at TEXT NOT NULL
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS payment_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receivable_id INTEGER NOT NULL,
                reference TEXT NOT NULL UNIQUE,
                payment_method TEXT NOT NULL,
                amount TEXT NOT NULL,
                paid_at TEXT NOT NULL,
                FOREIGN KEY(receivable_id) REFERENCES accounts_receivable(id)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS customer_records (
                customer_id TEXT PRIMARY KEY,
                total_charge_amount TEXT NOT NULL DEFAULT '0.00',
                total_paid_amount TEXT NOT NULL DEFAULT '0.00',
                outstanding_balance TEXT NOT NULL DEFAULT '0.00',
                last_payment_method TEXT,
                updated_at TEXT NOT NULL
            )""")
        return True

    initialize_customer_account_module()
    root.initialize_customer_account_module = initialize_customer_account_module
    root.post_charge_to_accounts_receivable = post_charge_to_accounts_receivable
    root.post_payment_to_accounts_receivable = post_payment_to_accounts_receivable
    root.get_customer_account_record = get_customer_account_record
    root.record_pos_customer_transaction = record_pos_customer_transaction

    for shortcut in ("F1", "F2", "F3", "F6", "F7"):
        def run_function_shortcut(event, key=shortcut):
            invoked = function_shortcuts.invoke(key)
            detail = f"Pressed {key} function-key shortcut"
            if invoked:
                detail += "; invoked the matching toolbar/action button"
            else:
                detail += "; no matching action button was found"
            log_audit_activity("FUNCTION_KEY_SHORTCUT", detail)
            return invoked

        root.bind_all(f"<{shortcut}>", run_function_shortcut)

    # Ensure the users table has a stable employee ID for every employee.
    # Works with .png files

    #root.iconphoto(False, icon)
    
    with sqlite3.connect("users.db") as connection:
        user_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(users)")
        }
        if "employee_id" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN employee_id TEXT")
        missing_employee_ids(connection).assign_all()

    # --- Customer record entry and save to accounts receivable module ---
    import tkinter as tk
    from tkinter import simpledialog, messagebox
    import sqlite3

    def save_customer_to_ar(name, contact, receipt, item, customer_id,
                            charge_amount, payment_amount=0,
                            payment_method=None, payment_reference=None,
                            transaction_date=None):
        # Post through the shared ledger first so the charge, payment method,
        # payment history, and customer account summary stay synchronized.
        result = record_pos_customer_transaction({
            "charge_id": receipt,
            "customer_id": customer_id,
            "charge_amount": charge_amount,
            "payment_amount": payment_amount,
            "payment_method": payment_method,
            "reference": payment_reference,
            "transaction_date": transaction_date,
        }, database="users.db")
        with sqlite3.connect("accounts_receivable.db") as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts_receivable (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT,
                    contact_number TEXT,
                    receipt_number TEXT,
                    item_credited TEXT,
                    transaction_date TEXT
                )
            """)
            columns = {row[1] for row in conn.execute("PRAGMA table_info(accounts_receivable)")}
            if "transaction_date" not in columns:
                conn.execute("ALTER TABLE accounts_receivable ADD COLUMN transaction_date TEXT")
            if "customer_id" not in columns:
                conn.execute("ALTER TABLE accounts_receivable ADD COLUMN customer_id TEXT")
            existing = conn.execute(
                "SELECT id FROM accounts_receivable WHERE receipt_number=? AND customer_id=? ORDER BY id DESC LIMIT 1",
                (receipt, customer_id),
            ).fetchone()
            values = (name, contact, receipt, item, transaction_date, customer_id)
            if existing:
                conn.execute(
                    """UPDATE accounts_receivable SET customer_name=?, contact_number=?,
                       receipt_number=?, item_credited=?, transaction_date=?, customer_id=?
                       WHERE id=?""",
                    (*values, existing[0]),
                )
            else:
                conn.execute(
                    """INSERT INTO accounts_receivable
                       (customer_name, contact_number, receipt_number, item_credited,
                        transaction_date, customer_id) VALUES (?, ?, ?, ?, ?, ?)""",
                    values,
                )

        # Keep the separate Account Receivables on Credited Items module in sync.
        try:
            charge = _receipt_decimal(charge_amount, "charge_amount")
            paid = _receipt_decimal(payment_amount, "payment_amount")
            balance = charge - paid
            status = "Paid" if balance == 0 else ("Partially Paid" if paid > 0 else "Pending")
            credited_date = str(transaction_date or datetime.now().strftime("%Y-%m-%d")).split("T")[0]
            with sqlite3.connect("users.db") as ar_conn:
                ar_conn.execute(
                    """CREATE TABLE IF NOT EXISTS account_receivables (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_name TEXT NOT NULL,
                        customer_contact TEXT NOT NULL DEFAULT '',
                        reference_no TEXT NOT NULL DEFAULT '',
                        credited_item TEXT NOT NULL,
                        original_amount REAL NOT NULL CHECK(original_amount >= 0),
                        amount_paid REAL NOT NULL DEFAULT 0,
                        balance REAL NOT NULL DEFAULT 0,
                        status TEXT NOT NULL DEFAULT 'Pending',
                        credited_date TEXT NOT NULL,
                        due_date TEXT NOT NULL DEFAULT '',
                        notes TEXT NOT NULL DEFAULT '',
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )"""
                )
                existing = ar_conn.execute(
                    "SELECT id FROM account_receivables WHERE reference_no=?",
                    (str(receipt).strip(),),
                ).fetchone()
                if existing:
                    ar_conn.execute(
                        """UPDATE account_receivables SET customer_name=?, customer_contact=?,
                           credited_item=?, original_amount=?, amount_paid=?, balance=?, status=?,
                           credited_date=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                        (name, contact, item, float(charge), float(paid), float(balance),
                         status, credited_date, existing[0]),
                    )
                else:
                    ar_conn.execute(
                        """INSERT INTO account_receivables
                           (customer_name, customer_contact, reference_no, credited_item,
                            original_amount, amount_paid, balance, status, credited_date)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (name, contact, str(receipt).strip(), item, float(charge), float(paid),
                         float(balance), status, credited_date),
                    )
        except (sqlite3.Error, ValueError):
            # The shared ledger remains authoritative; report later save failures through callers.
            pass

        customer_record = fetch_customer_record_by_charge(receipt, customer_id)
        return {"posting": result, "customer_record": customer_record}

    def fetch_customer_record_by_charge(charge_id, customer_id=None, database="users.db"):
        """Fetch a charge, customer account, and the charge's payment method."""
        charge_id = str(charge_id or "").strip()
        if not charge_id:
            raise ValueError("charge_id is required")

        with sqlite3.connect(database, timeout=30) as conn:
            charge = conn.execute(
                """SELECT customer_id, charge_amount, paid_amount, balance, status
                   FROM accounts_receivable WHERE charge_id=?""",
                (charge_id,),
            ).fetchone()
            if charge is None:
                raise ValueError("charge_id was not found in accounts receivable")

            linked_customer_id = charge[0]
            if customer_id is not None:
                customer_id = str(customer_id).strip()
                if customer_id and customer_id != linked_customer_id:
                    raise ValueError("charge_id does not belong to this customer")

            payment = conn.execute(
                """SELECT pt.payment_method, pt.reference, pt.amount, pt.paid_at
                   FROM payment_transactions pt
                   JOIN accounts_receivable ar ON ar.id=pt.receivable_id
                   WHERE ar.charge_id=?
                   ORDER BY pt.paid_at DESC, pt.id DESC LIMIT 1""",
                (charge_id,),
            ).fetchone()

        customer_record = get_customer_account_record(linked_customer_id, database)
        return {
            "charge_id": charge_id,
            "customer_id": linked_customer_id,
            "charge_amount": charge[1],
            "paid_amount": charge[2],
            "balance": charge[3],
            "status": charge[4],
            "payment_method": payment[0] if payment else None,
            "payment_reference": payment[1] if payment else None,
            "payment_amount": payment[2] if payment else None,
            "paid_at": payment[3] if payment else None,
            "customer_account": customer_record,
        }

    root.fetch_customer_record_by_charge = fetch_customer_record_by_charge

    def prompt_and_save_customer():
        customer_id = simpledialog.askstring("Customer ID", "Enter customer ID:")
        if not customer_id:
            return
        customer_id = str(customer_id).strip()

        name = ""
        contact = ""
        with sqlite3.connect("accounts_receivable.db") as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS customer_profiles (
                    customer_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    address TEXT NOT NULL,
                    contact_number TEXT NOT NULL,
                    valid_id_number TEXT NOT NULL,
                    id_type TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
            """)
            profile = conn.execute(
                "SELECT name, contact_number FROM customer_profiles WHERE customer_id=?",
                (customer_id,),
            ).fetchone()
            if profile:
                name, contact = profile

        receipt = simpledialog.askstring("Receipt Number", "Enter receipt number:")
        if not receipt:
            return
        item = simpledialog.askstring("Item Credited", "Enter item credited:")
        if not item:
            return
        charge_amount = simpledialog.askstring("Charge Amount", "Enter total charge amount:")
        if not charge_amount:
            return
        transaction_date = simpledialog.askstring(
            "Transaction Date", "Enter charge/payment date (YYYY-MM-DD):",
            initialvalue=datetime.now().date().isoformat(),
        )
        if not transaction_date:
            return
        payment_amount = simpledialog.askstring(
            "Payment Amount", "Enter amount paid now (0 if unpaid):", initialvalue="0"
        )
        if payment_amount is None:
            return
        payment_method = payment_reference = None
        try:
            if _receipt_decimal(payment_amount, "payment_amount") > 0:
                payment_method = simpledialog.askstring(
                    "Payment Method", "Enter method (CASH, GCASH, MAYA, QR PH, BANK_TRANSFER, CARD, CHECK):"
                )
                if not payment_method:
                    return
                payment_reference = simpledialog.askstring(
                    "Payment Reference", "Enter unique payment reference:"
                )
                if not payment_reference:
                    return
            save_customer_to_ar(
                name, contact, receipt, item, customer_id, charge_amount,
                payment_amount, payment_method, payment_reference, transaction_date,
            )
        except (ValueError, sqlite3.Error) as exc:
            messagebox.showerror("Not Saved", str(exc))
            return
        messagebox.showinfo(
            "Saved", "Customer record linked to Accounts Receivable and payment ledger."
        )

    def open_customer_record_window(_event=None, customer_id="", profile_only=False):
        """Open a window to add, search, update, and delete customer records."""
        window = tk.Toplevel(root)
        window.title("Customer Records")
        window.geometry("520x560")
        window.resizable(False, False)
        window.transient(root)

        with sqlite3.connect("accounts_receivable.db") as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS customer_profiles (
                    customer_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    address TEXT NOT NULL,
                    contact_number TEXT NOT NULL,
                    valid_id_number TEXT NOT NULL,
                    id_type TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
            """)
            profile_columns = {
                row[1] for row in conn.execute("PRAGMA table_info(customer_profiles)")
            }
            if "id_type" not in profile_columns:
                conn.execute(
                    "ALTER TABLE customer_profiles ADD COLUMN id_type TEXT NOT NULL DEFAULT ''"
                )

        if profile_only:
            window.title("Add Customer Record")
            window.geometry("420x330")
            form = tk.Frame(window, padx=15, pady=12)
            form.pack(fill="both", expand=True)
            profile_fields = {}
            for row, (label, key) in enumerate((
                ("Customer ID", "customer_id"),
                ("Name", "name"),
                ("Address", "address"),
                ("Contact Number", "contact"),
                ("Valid ID Number", "valid_id_number"),
                ("ID Type", "id_type"),
            )):
                tk.Label(form, text=label + ":").grid(row=row, column=0, sticky="w", pady=6)
                entry = tk.Entry(form, width=34)
                entry.grid(row=row, column=1, padx=(8, 0), pady=6)
                profile_fields[key] = entry
            profile_fields["customer_id"].insert(0, str(customer_id or ""))

            def save_profile():
                values = {key: entry.get().strip() for key, entry in profile_fields.items()}
                if not all(values.values()):
                    messagebox.showwarning(
                        "Missing Information", "Complete all customer record fields.", parent=window
                    )
                    return
                try:
                    with sqlite3.connect("accounts_receivable.db") as conn:
                        conn.execute(
                            """INSERT INTO customer_profiles
                               (customer_id, name, address, contact_number, valid_id_number, id_type, updated_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?)
                               ON CONFLICT(customer_id) DO UPDATE SET
                                   name=excluded.name, address=excluded.address,
                                   contact_number=excluded.contact_number,
                                   valid_id_number=excluded.valid_id_number,
                                   id_type=excluded.id_type,
                                   updated_at=excluded.updated_at""",
                            (values["customer_id"], values["name"], values["address"],
                             values["contact"], values["valid_id_number"], values["id_type"],
                             datetime.now().isoformat(timespec="seconds")),
                        )
                except sqlite3.Error as exc:
                    messagebox.showerror("Customer Record Error", str(exc), parent=window)
                    return
                messagebox.showinfo(
                    "Customer Record Saved",
                    "Customer record added. Retry checkout to charge this account.",
                    parent=window,
                )
                window.destroy()

            tk.Button(form, text="Save Customer Record", command=save_profile).grid(
                row=6, column=0, columnspan=2, pady=12
            )
            return

        labels = (
            ("Search Customer ID or Name", "customer_id"), ("Name", "name"),
            ("Contact Number", "contact"), ("Charge ID / Receipt", "receipt"),
            ("Item", "item"), ("Charge Amount", "charge_amount"),
            ("Payment Amount", "payment_amount"),
            ("Payment Method", "payment_method"),
            ("Payment Reference", "payment_reference"),
            ("Transaction Date", "transaction_date"),
        )
        fields = {}
        form = tk.Frame(window, padx=15, pady=12)
        form.pack(fill="both", expand=True)

        qr_photo_path = {"path": ""}

        def supports_payment_qr(method):
            normalized = str(method or "").strip().upper().replace(" ", "_")
            return normalized in {"GCASH", "MAYA", "PAYMAYA", "BANK_TRANSFER"}

        def select_payment_qr():
            image_path = filedialog.askopenfilename(
                parent=window,
                title="Select Payment QR Photo",
                filetypes=(("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All files", "*.*")),
            )
            if not image_path:
                return
            try:
                qr_window = tk.Toplevel(window)
                qr_window.title("Payment QR Code")
                qr_window.transient(window)
                if Image is not None and ImageTk is not None:
                    qr_image = Image.open(image_path)
                    qr_image.thumbnail((460, 460))
                    photo = ImageTk.PhotoImage(qr_image)
                else:
                    photo = tk.PhotoImage(file=image_path)
                image_label = tk.Label(qr_window, image=photo)
                image_label.image = photo
                image_label.pack(padx=10, pady=10)
                tk.Label(qr_window, text=os.path.basename(image_path)).pack(pady=(0, 8))
                qr_photo_path["path"] = image_path
                qr_button.config(text="Change QR Photo")
            except Exception as exc:
                if "qr_window" in locals() and qr_window.winfo_exists():
                    qr_window.destroy()
                messagebox.showerror("QR Photo", f"Unable to display the selected image: {exc}", parent=window)

        def update_qr_button(_event=None):
            if supports_payment_qr(fields["payment_method"].get()):
                qr_button.grid()
            else:
                qr_button.grid_remove()

        for row, (label_text, key) in enumerate(labels):
            tk.Label(form, text=label_text + ":").grid(row=row, column=0, sticky="w", pady=5)
            initial = datetime.now().date().isoformat() if key == "transaction_date" else ""
            if key == "payment_amount":
                initial = "0"
            elif key == "customer_id":
                initial = str(customer_id or "")
            if key == "payment_method":
                fields[key] = ttk.Combobox(
                    form,
                    width=39,
                    values=("GCASH", "BANK_TRANSFER", "PAYMAYA", "CASH", "CARD", "CHECK"),
                )
                fields[key].bind("<<ComboboxSelected>>", update_qr_button)
                fields[key].bind("<KeyRelease>", update_qr_button)
                qr_button = tk.Button(form, text="Select QR Photo", command=select_payment_qr)
                qr_button.grid(row=row, column=2, padx=(2, 0), pady=5, sticky="w")
                qr_button.grid_remove()
            else:
                fields[key] = tk.Entry(form, width=24 if key == "customer_id" else 42)
            fields[key].insert(0, initial)
            fields[key].grid(row=row, column=1, pady=5, padx=(8, 8))

            if key == "customer_id":
                try:
                    with sqlite3.connect("users.db") as conn:
                        total_receivable = conn.execute(
                            "SELECT COALESCE(SUM(CAST(charge_amount AS REAL)), 0) "
                            "FROM accounts_receivable"
                        ).fetchone()[0]
                except sqlite3.Error:
                    total_receivable = 0

                tk.Label(
                    form,
                    text=f"Total Balance Receivable:\n{float(total_receivable or 0):,.2f}",
                    fg="dark red",
                    justify="left",
                ).grid(row=row, column=2, sticky="w", padx=(4, 0), pady=5)

        status = tk.Label(form, text="", fg="blue", wraplength=430)
        status.grid(row=len(labels), column=0, columnspan=2, pady=(8, 0))

        def ensure_customer_table():
            with sqlite3.connect("accounts_receivable.db") as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS accounts_receivable (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_name TEXT,
                        contact_number TEXT,
                        receipt_number TEXT,
                        item_credited TEXT,
                        transaction_date TEXT,
                        customer_id TEXT
                    )
                """)
                columns = {row[1] for row in conn.execute("PRAGMA table_info(accounts_receivable)")}
                if "transaction_date" not in columns:
                    conn.execute("ALTER TABLE accounts_receivable ADD COLUMN transaction_date TEXT")
                if "customer_id" not in columns:
                    conn.execute("ALTER TABLE accounts_receivable ADD COLUMN customer_id TEXT")

        def refresh_remaining_balance(customer_id):
            """Recompute and display the authoritative remaining A/R balance."""
            customer_id = str(customer_id or "").strip()
            if not customer_id:
                return
            try:
                account_record = get_customer_account_record(customer_id, database="users.db")
                if account_record:
                    total_receivable = float(account_record["total_charge_amount"] or 0)
                    remaining_balance = max(float(account_record["outstanding_balance"] or 0), 0.0)
                else:
                    with sqlite3.connect("users.db") as conn:
                        totals = conn.execute(
                            "SELECT "
                            "COALESCE(SUM(CAST(charge_amount AS REAL)), 0), "
                            "COALESCE(SUM(CAST(balance AS REAL)), 0) "
                            "FROM accounts_receivable WHERE customer_id=?",
                            (customer_id,),
                        ).fetchone()
                    total_receivable = float(totals[0] or 0)
                    remaining_balance = max(float(totals[1] or 0), 0.0)
                total_label.config(text=f"Total Balance: {total_receivable:,.2f}")
                remaining_label.config(text=f"Remaining Balance: {remaining_balance:,.2f}")
            except (sqlite3.Error, ValueError, TypeError):
                total_label.config(text="Total Balance: unavailable")
                remaining_label.config(text="Remaining Balance: unavailable")

        def recompute_entered_balance(*_args):
            """Preview the balance left after the payment entered in the form."""
            try:
                charge = float(fields["charge_amount"].get().strip() or 0)
                payment = float(fields["payment_amount"].get().strip() or 0)
                remaining = charge - payment
                remaining_label.config(text=f"Remaining Balance: {remaining:,.2f}")
            except ValueError:
                remaining_label.config(text="Remaining Balance: —")

        fields["charge_amount"].bind("<KeyRelease>", recompute_entered_balance)
        fields["payment_amount"].bind("<KeyRelease>", recompute_entered_balance)

        def load_customer():
            search_term = fields["customer_id"].get().strip()
            if not search_term:
                messagebox.showwarning("Customer Record", "Enter a Customer ID or name to search.")
                return
            ensure_customer_table()
            row = None
            resolved_customer_id = ""
            resolved_profile = None

            with sqlite3.connect("accounts_receivable.db") as conn:
                # Search directly by customer ID or by all/partial customer names.
                row = conn.execute("""
                    SELECT customer_id, customer_name, contact_number, receipt_number,
                           item_credited, transaction_date
                    FROM accounts_receivable
                    WHERE TRIM(COALESCE(customer_id, '')) LIKE ?
                       OR COALESCE(customer_name, '') LIKE ? COLLATE NOCASE
                    ORDER BY CASE
                        WHEN TRIM(COALESCE(customer_id, ''))=? THEN 0
                        WHEN LOWER(TRIM(COALESCE(customer_name, '')))=LOWER(TRIM(?)) THEN 1
                        ELSE 2
                    END, id DESC
                    LIMIT 1
                """, (f"%{search_term}%", f"%{search_term}%", search_term, search_term)).fetchone()

                # Customer profiles provide names even when an older credited-item
                # row is missing or contains only the customer ID.
                profile = conn.execute("""
                    SELECT customer_id, name, contact_number
                    FROM customer_profiles
                    WHERE TRIM(customer_id) LIKE ?
                       OR name LIKE ? COLLATE NOCASE
                    ORDER BY CASE
                        WHEN TRIM(customer_id)=? THEN 0
                        WHEN LOWER(TRIM(name))=LOWER(TRIM(?)) THEN 1
                        ELSE 2
                    END, updated_at DESC
                    LIMIT 1
                """, (f"%{search_term}%", f"%{search_term}%", search_term, search_term)).fetchone()

                if profile:
                    resolved_customer_id = str(profile[0] or "").strip()
                    resolved_profile = profile

                    # A profile match is authoritative for name/contact, but retain
                    # the newest credited-item receipt and item for that customer.
                    profile_row = conn.execute("""
                        SELECT customer_id, customer_name, contact_number, receipt_number,
                               item_credited, transaction_date
                        FROM accounts_receivable
                        WHERE TRIM(COALESCE(customer_id, ''))=?
                        ORDER BY id DESC LIMIT 1
                    """, (resolved_customer_id,)).fetchone()
                    if profile_row:
                        row = profile_row

            if row is None:
                if resolved_customer_id:
                    with sqlite3.connect("users.db") as conn:
                        ledger_row = conn.execute("""
                            SELECT charge_id, created_at
                            FROM accounts_receivable
                            WHERE TRIM(customer_id)=?
                            ORDER BY id DESC LIMIT 1
                        """, (resolved_customer_id,)).fetchone()
                    row = (
                        resolved_customer_id,
                        resolved_profile[1] or resolved_customer_id,
                        resolved_profile[2] or "",
                        ledger_row[0] if ledger_row else "",
                        "Charge on Account" if ledger_row else "",
                        ledger_row[1] if ledger_row else datetime.now().date().isoformat(),
                    )

            if row is None:
                status.config(text="No customer found. Enter a valid Customer ID or name.", fg="blue")
                return

            customer_id = str(row[0] or "").strip()
            fields["customer_id"].delete(0, "end")
            fields["customer_id"].insert(0, customer_id)
            try:
                # Recompute from the current A/R ledger so search/load reflects recent charges and payments.
                with sqlite3.connect("users.db") as conn:
                    totals = conn.execute(
                        "SELECT "
                        "COALESCE(SUM(CAST(charge_amount AS REAL)), 0), "
                        "COALESCE(SUM(CAST(paid_amount AS REAL)), 0) "
                        "FROM accounts_receivable WHERE TRIM(customer_id)=?",
                        (customer_id,),
                    ).fetchone()
                total_receivable = float(totals[0] or 0)
                total_paid = float(totals[1] or 0)
                remaining_balance = max(total_receivable - total_paid, 0.0)
                total_label.config(text=f"Total Balance: {total_receivable:,.2f}")
                remaining_label.config(text=f"Remaining Balance: {remaining_balance:,.2f}")
            except sqlite3.Error:
                total_label.config(text="Total Balance: unavailable")
                remaining_label.config(text="Remaining Balance: unavailable")
            values = (row[1] or "", row[2] or "", row[3] or "", row[4] or "", row[5] or "")
            for key, value in zip(("name", "contact", "receipt", "item", "transaction_date"), values):
                fields[key].delete(0, "end")
                fields[key].insert(0, value)
            try:
                ledger_record = fetch_customer_record_by_charge(
                    fields["receipt"].get(), customer_id, database="users.db"
                )
            except ValueError:
                ledger_record = None
            if ledger_record:
                for key, value in (
                    ("charge_amount", ledger_record["charge_amount"]),
                    ("payment_amount", ledger_record["payment_amount"] or "0"),
                    ("payment_method", ledger_record["payment_method"] or ""),
                    ("payment_reference", ledger_record["payment_reference"] or ""),
                    ("transaction_date", ledger_record["paid_at"] or fields["transaction_date"].get()),
                ):
                    fields[key].delete(0, "end")
                    fields[key].insert(0, value)
                status.config(
                    text=(f"Charge linked. Balance: {ledger_record['balance']} "
                          f"({ledger_record['status']}). Saving updates the customer account automatically."),
                    fg="green",
                )
            else:
                status.config(text="Customer found. Update the fields and save.", fg="green")

        fields["customer_id"].bind("<Return>", lambda _event: load_customer())

        def delete_customer():
            customer_id = fields["customer_id"].get().strip()
            if not customer_id:
                messagebox.showwarning("Delete Customer", "Enter a Customer ID to delete.")
                return
            if not messagebox.askyesno(
                "Delete Customer",
                f"Delete all records for Customer ID {customer_id}?",
            ):
                return

            try:
                ensure_customer_table()
                with sqlite3.connect("accounts_receivable.db") as conn:
                    local_rows = conn.execute(
                        "DELETE FROM accounts_receivable WHERE customer_id=?",
                        (customer_id,),
                    ).rowcount

                with sqlite3.connect("users.db") as conn:
                    ledger_rows = conn.execute(
                        "DELETE FROM accounts_receivable WHERE customer_id=?",
                        (customer_id,),
                    ).rowcount
                    conn.execute(
                        "DELETE FROM customer_records WHERE customer_id=?",
                        (customer_id,),
                    )
                    conn.commit()

                for entry in fields.values():
                    entry.delete(0, "end")
                fields["payment_amount"].insert(0, "0")
                fields["transaction_date"].insert(0, datetime.now().date().isoformat())
                status.config(
                    text=(f"Customer record deleted. {local_rows} local and "
                          f"{ledger_rows} ledger record(s) removed."),
                    fg="green",
                )
                messagebox.showinfo("Deleted", "Customer record deleted successfully.")
            except sqlite3.Error as exc:
                messagebox.showerror("Delete Failed", str(exc))

        def save_customer():
            values = {key: entry.get().strip() for key, entry in fields.items()}
            required = ("customer_id", "name", "contact", "receipt", "item", "charge_amount")
            if any(not values[key] for key in required):
                messagebox.showwarning("Missing Information", "Please complete all required fields.")
                return

            try:
                ensure_customer_table()
                with sqlite3.connect("accounts_receivable.db") as conn:
                    existing = conn.execute(
                        "SELECT id FROM accounts_receivable WHERE customer_id=? ORDER BY id DESC LIMIT 1",
                        (values["customer_id"],),
                    ).fetchone()
                    if existing:
                        conn.execute("""
                            UPDATE accounts_receivable
                            SET customer_name=?, contact_number=?, receipt_number=?,
                                item_credited=?, transaction_date=?
                            WHERE id=?
                        """, (values["name"], values["contact"], values["receipt"],
                              values["item"], values["transaction_date"], existing[0]))
                    else:
                        conn.execute("""
                            INSERT INTO accounts_receivable
                            (customer_name, contact_number, receipt_number, item_credited,
                             transaction_date, customer_id)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (values["name"], values["contact"], values["receipt"],
                              values["item"], values["transaction_date"], values["customer_id"]))

                save_customer_to_ar(
                    values["name"], values["contact"], values["receipt"], values["item"],
                    values["customer_id"], values["charge_amount"], values["payment_amount"],
                    values["payment_method"].upper() or None,
                    values["payment_reference"] or None,
                    values["transaction_date"],
                )
            except (ValueError, sqlite3.Error) as exc:
                messagebox.showerror("Not Saved", str(exc))
                return

            status.config(text="Customer record saved successfully.", fg="green")
            messagebox.showinfo("Saved", "Customer record and Accounts Receivable were updated.")

        def view_all_customer_records():
            ensure_customer_table()

            records = []
            local_details = {}
            profile_details = {}

            # POS checkout charges are stored in users.db. Read the authoritative
            # A/R ledger first so every "Charge to Account" transaction is visible,
            # even if the older local display table is missing or out of date.
            with sqlite3.connect("accounts_receivable.db") as conn:
                local_rows = conn.execute("""
                    SELECT customer_id, customer_name, contact_number, receipt_number,
                           item_credited, transaction_date
                    FROM accounts_receivable
                    ORDER BY id DESC
                """).fetchall()
                for customer_id, name, contact, receipt, item, transaction_date in local_rows:
                    key = (str(customer_id or "").strip(), str(receipt or "").strip())
                    local_details[key] = (name or "", contact or "", item or "", transaction_date or "")

                profile_table = conn.execute("""
                    SELECT 1 FROM sqlite_master
                    WHERE type='table' AND name='customer_profiles'
                """).fetchone()
                if profile_table:
                    for customer_id, name, address, contact, valid_id in conn.execute("""
                        SELECT customer_id, name, address, contact_number, valid_id_number
                        FROM customer_profiles
                    """).fetchall():
                        profile_details[str(customer_id or "").strip()] = (
                            name or "", contact or "", address or "", valid_id or ""
                        )

            with sqlite3.connect("users.db") as conn:
                ledger_rows = conn.execute("""
                    SELECT charge_id, customer_id, charge_amount, paid_amount,
                           balance, status, created_at
                    FROM accounts_receivable
                    ORDER BY id DESC
                """).fetchall()

            ledger_keys = set()
            for receipt, customer_id, charge_amount, paid_amount, balance, status_text, created_at in ledger_rows:
                customer_id = str(customer_id or "").strip()
                receipt = str(receipt or "").strip()
                key = (customer_id, receipt)
                ledger_keys.add(key)
                local = local_details.get(key)

                if local:
                    name, contact, item, transaction_date = local
                else:
                    name, contact, address, valid_id = profile_details.get(customer_id, ("", "", "", ""))
                    item = "Charge on Account"
                    transaction_date = created_at or ""

                records.append((
                    customer_id, name or customer_id,
                    contact or "", receipt,
                    item or "Charge on Account",
                    str(charge_amount or "0"), str(paid_amount or "0"),
                    str(balance or "0"), str(status_text or ""),
                    transaction_date or "",
                ))

            # Also show locally recorded credited items when a checkout could
            # not be mirrored to the authoritative users.db ledger.
            for customer_id, name, contact, receipt, item, transaction_date in local_rows:
                customer_id = str(customer_id or "").strip()
                receipt = str(receipt or "").strip()
                key = (customer_id, receipt)
                if key in ledger_keys:
                    continue
                records.append((
                    customer_id, name or customer_id, contact or "", receipt,
                    item or "Charge on Account", "0", "0", "0",
                    "Not in ledger", transaction_date or "",
                ))
                ledger_keys.add(key)

            view = tk.Toplevel(window)
            view.title("All Customer Records")

            # Use nearly the full available screen and a multi-column table so
            # every customer field and every returned record remains visible.
            screen_width = view.winfo_screenwidth()
            screen_height = view.winfo_screenheight()
            window_width = max(1000, screen_width - 20)
            window_height = max(600, screen_height - 20)
            view.geometry(f"{window_width}x{window_height}+{max(0, (screen_width-window_width)//2)}+{max(0, (screen_height-window_height)//2)}")
            view.minsize(1000, 600)
            view.transient(window)

            search_bar = tk.Frame(view)
            search_bar.pack(fill="x", padx=10, pady=(10, 0))
            tk.Label(search_bar, text="Customer ID:").pack(side="left")
            search_entry = tk.Entry(search_bar, width=24)
            search_entry.pack(side="left", padx=6)

            frame = tk.Frame(view)
            frame.pack(fill="both", expand=True, padx=10, pady=10)

            from tkinter import ttk
            columns = (
                "customer_id", "name", "contact", "receipt", "item",
                "charge", "paid", "balance", "status", "date",
                "customer_paid_total", "customer_payable_total",
            )
            headings = (
                "Customer ID", "Name", "Contact", "Receipt", "Item",
                "Charge", "Paid", "Balance", "Status", "Date",
                "Customer Paid Total", "Customer Payable Total",
            )
            tree = ttk.Treeview(frame, columns=columns, show="headings")
            style = ttk.Style(view)
            style.configure("CustomerRecords.Treeview", rowheight=34)
            tree.configure(style="CustomerRecords.Treeview")

            minimum_widths = (100, 150, 120, 110, 180, 110, 110, 110, 110, 110)
            for column, heading, minimum_width in zip(columns, headings, minimum_widths):
                tree.heading(column, text=heading, anchor="w")
                tree.column(
                    column,
                    width=minimum_width,
                    minwidth=minimum_width,
                    anchor="w",
                    stretch=True,
                )

            def display_record(record):
                return tuple(record)

            def resize_display_columns(event):
                available_width = max(1000, event.width - 22)
                weights = (0.08, 0.12, 0.10, 0.09, 0.16, 0.09, 0.09, 0.09, 0.09, 0.09)
                for index, (column, weight) in enumerate(zip(columns, weights)):
                    tree.column(column, width=max(minimum_widths[index], int(available_width * weight)))

            frame.bind("<Configure>", resize_display_columns)

            vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
            horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
            tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
            tree.grid(row=0, column=0, sticky="nsew")
            vertical.grid(row=0, column=1, sticky="ns")
            horizontal.grid(row=1, column=0, sticky="ew")
            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)

            record_items = {}
            for record in records:
                item_id = tree.insert("", "end", values=display_record(record))
                record_items[item_id] = record

            totals_frame = tk.Frame(view)
            totals_frame.pack(fill="x", padx=10, pady=(0, 4))
            total_paid_label = tk.Label(
                totals_frame,
                text="Total Customer Paid Amount: 0.00",
                font=("Segoe UI", 10, "bold"),
                fg="#1976D2",
            )
            total_paid_label.pack(side="left", padx=(0, 30))
            total_payable_label = tk.Label(
                totals_frame,
                text="Total Customer Payable Amount: 0.00",
                font=("Segoe UI", 10, "bold"),
                fg="#C62828",
            )
            total_payable_label.pack(side="left")

            def refresh_record_totals(filtered_records=None):
                total_paid = 0.0
                total_payable = 0.0
                source_records = record_items.values() if filtered_records is None else filtered_records
                for record in source_records:
                    try:
                        total_paid += float(record[6] or 0)
                    except (TypeError, ValueError):
                        pass
                    try:
                        total_payable += max(float(record[7] or 0), 0.0)
                    except (TypeError, ValueError):
                        pass
                total_paid_label.config(text=f"Total Customer Paid Amount: {total_paid:,.2f}")
                total_payable_label.config(text=f"Total Customer Payable Amount: {total_payable:,.2f}")

            refresh_record_totals()

            def search_customer_id():
                term = search_entry.get().strip().casefold()
                matching_records = []
                for item_id, record in record_items.items():
                    matches = (
                        not term
                        or term in str(record[0]).casefold()
                        or term in str(record[1]).casefold()
                    )
                    if matches:
                        matching_records.append(record)
                    if not matches:
                        if tree.exists(item_id) and tree.parent(item_id) == "":
                            tree.detach(item_id)
                    elif tree.exists(item_id) and tree.parent(item_id) == "":
                        continue
                    else:
                        tree.reattach(item_id, "", "end")
                refresh_record_totals(matching_records)

            def edit_selected_record():
                selection = tree.selection()
                if not selection:
                    messagebox.showwarning("Edit Customer Record", "Select a customer record first.", parent=view)
                    return
                record = record_items.get(selection[0])
                if not record:
                    return
                values = {
                    "customer_id": record[0], "name": record[1], "contact": record[2],
                    "receipt": record[3], "item": record[4], "charge_amount": record[5],
                    "payment_amount": "0", "payment_method": "", "payment_reference": "",
                    "transaction_date": record[9],
                }
                for key, value in values.items():
                    fields[key].delete(0, "end")
                    fields[key].insert(0, str(value or ""))
                status.config(text="Record loaded for editing. Use Save / Update to apply changes.", fg="green")
                view.destroy()
                window.lift()

            def receive_payment():
                selection = tree.selection()
                if not selection:
                    messagebox.showwarning(
                        "Receive Payment", "Select a customer record first.", parent=view
                    )
                    return
                item_id = selection[0]
                record = record_items.get(item_id)
                if not record or not str(record[3] or "").strip():
                    messagebox.showwarning(
                        "Receive Payment", "The selected record has no charge receipt.", parent=view
                    )
                    return

                customer_id = str(record[0] or "").strip()
                charge_id = str(record[3]).strip()
                try:
                    charge = fetch_customer_record_by_charge(charge_id, customer_id, database="users.db")
                    outstanding = _receipt_decimal(charge["balance"] or 0, "outstanding balance")
                except (ValueError, sqlite3.Error) as exc:
                    messagebox.showerror("Receive Payment", str(exc), parent=view)
                    return

                if outstanding <= 0:
                    messagebox.showinfo(
                        "Receive Payment", "This customer record is already fully paid.", parent=view
                    )
                    return

                amount_text = simpledialog.askstring(
                    "Receive Payment",
                    f"Outstanding balance: {float(outstanding):,.2f}\n"
                    "Enter payment amount (partial or full):",
                    parent=view,
                )
                if amount_text is None:
                    return
                try:
                    payment_amount = _receipt_decimal(amount_text, "payment_amount")
                    if payment_amount <= 0:
                        raise ValueError("Enter a valid payment amount greater than zero.")
                    if payment_amount > outstanding:
                        raise ValueError(
                            f"Payment exceeds the outstanding balance of {float(outstanding):,.2f}."
                        )
                except (ValueError, TypeError) as exc:
                    messagebox.showerror("Invalid Payment", str(exc), parent=view)
                    return

                payment_method = simpledialog.askstring(
                    "Payment Method",
                    "Enter method (CASH, GCASH, MAYA, QR PH, BANK_TRANSFER, CARD, CHECK):",
                    parent=view,
                )
                if payment_method is None:
                    return
                payment_method = payment_method.strip().upper()
                if payment_method not in CUSTOMER_ACCOUNT_PAYMENT_METHODS:
                    messagebox.showerror(
                        "Invalid Payment Method",
                        "Enter a valid payment method: CASH, GCASH, MAYA, QR PH, BANK_TRANSFER, CARD, or CHECK.",
                        parent=view,
                    )
                    return

                payment_reference = simpledialog.askstring(
                    "Payment Reference", "Enter a unique payment reference:", parent=view
                )
                if payment_reference is None:
                    return
                payment_reference = payment_reference.strip()
                if not payment_reference:
                    messagebox.showerror(
                        "Invalid Payment Reference", "Payment reference is required.", parent=view
                    )
                    return

                try:
                    result = post_payment_to_accounts_receivable(
                        charge_id=charge_id,
                        customer_id=customer_id,
                        payment_amount=payment_amount,
                        payment_method=payment_method,
                        reference=payment_reference,
                        database="users.db",
                        transaction_date=datetime.now().isoformat(timespec="seconds"),
                    )

                    new_paid = _receipt_decimal(result["paid_amount"] or 0, "paid_amount")
                    new_balance = _receipt_decimal(result["balance"] or 0, "balance")
                    new_status = "Paid" if new_balance == 0 else "Partially Paid"

                    # Keep the separate credited-items summary synchronized.
                    with sqlite3.connect("users.db", timeout=30) as conn:
                        existing_summary = conn.execute(
                            "SELECT id FROM account_receivables WHERE reference_no=?",
                            (charge_id,),
                        ).fetchone()
                        summary_status = "Paid" if new_balance == 0 else "Partially Paid"
                        if existing_summary:
                            conn.execute(
                                "UPDATE account_receivables SET amount_paid=?, balance=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                                (float(new_paid), float(new_balance), summary_status, existing_summary[0]),
                            )
                except (sqlite3.Error, ValueError) as exc:
                    messagebox.showerror("Payment Not Recorded", str(exc), parent=view)
                    return

                updated_record = (
                    *record[:6], str(new_paid), str(new_balance), new_status, *record[9:]
                )
                record_items[item_id] = updated_record
                tree.item(item_id, values=display_record(updated_record))
                search_customer_id()
                messagebox.showinfo(
                    "Payment Received",
                    f"Payment of {float(payment_amount):,.2f} recorded. Remaining balance: {float(new_balance):,.2f}",
                    parent=view,
                )

            def view_full_size_item_image():
                selection = tree.selection()
                if not selection:
                    messagebox.showwarning(
                        "Item Image", "Select a customer record first.", parent=view
                    )
                    return
                record = record_items.get(selection[0])
                if not record:
                    return

                image_path = str(record[4] or "").strip()
                if not os.path.isfile(image_path):
                    image_path = filedialog.askopenfilename(
                        parent=view,
                        title="Select Item Image",
                        filetypes=(("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                                   ("All files", "*.*")),
                    )
                if not image_path:
                    return

                try:
                    if Image is not None and ImageTk is not None:
                        source_image = Image.open(image_path)
                        photo = ImageTk.PhotoImage(source_image)
                        image_width, image_height = source_image.size
                    else:
                        photo = tk.PhotoImage(file=image_path)
                        image_width, image_height = photo.width(), photo.height()

                    image_window = tk.Toplevel(view)
                    image_window.title(f"Item Image — {os.path.basename(image_path)}")
                    image_window.transient(view)
                    canvas = tk.Canvas(image_window, highlightthickness=0)
                    horizontal = ttk.Scrollbar(
                        image_window, orient="horizontal", command=canvas.xview
                    )
                    vertical = ttk.Scrollbar(
                        image_window, orient="vertical", command=canvas.yview
                    )
                    canvas.configure(
                        xscrollcommand=horizontal.set,
                        yscrollcommand=vertical.set,
                        scrollregion=(0, 0, image_width, image_height),
                    )
                    canvas.grid(row=0, column=0, sticky="nsew")
                    vertical.grid(row=0, column=1, sticky="ns")
                    horizontal.grid(row=1, column=0, sticky="ew")
                    image_window.rowconfigure(0, weight=1)
                    image_window.columnconfigure(0, weight=1)
                    canvas.create_image(0, 0, anchor="nw", image=photo)
                    canvas.image = photo
                    image_window.geometry(
                        f"{min(image_width, 1000)}x{min(image_height, 750)}"
                    )
                except Exception as exc:
                    messagebox.showerror(
                        "Item Image", f"Unable to display the image: {exc}", parent=view
                    )

            tk.Button(search_bar, text="Search ID", command=search_customer_id).pack(side="left", padx=4)
            tk.Button(search_bar, text="Show All", command=lambda: (search_entry.delete(0, "end"), search_customer_id())).pack(side="left", padx=4)

            def build_customer_records_pdf(pdf_path, export_records=None, report_title="All Customer Records"):
                export_records = records if export_records is None else export_records
                try:
                    from reportlab.lib import colors
                    from reportlab.lib.pagesizes import landscape, letter
                    from reportlab.lib.styles import getSampleStyleSheet
                    from reportlab.lib.units import inch
                    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
                except ImportError:
                    import sys

                    messagebox.showinfo(
                        "Installing ReportLab",
                        "ReportLab is required for PDF export. It is being installed now.",
                        parent=view,
                    )
                    subprocess.check_call(
                        [sys.executable, "-m", "pip", "install", "--upgrade", "reportlab"]
                    )
                    from reportlab.lib import colors
                    from reportlab.lib.pagesizes import landscape, letter
                    from reportlab.lib.styles import getSampleStyleSheet
                    from reportlab.lib.units import inch
                    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

                styles = getSampleStyleSheet()
                cell_style = styles["BodyText"]
                cell_style.fontSize = 7
                cell_style.leading = 8

                def pdf_text(value):
                    text = str(value or "")
                    return (text.replace("&", "&amp;")
                                .replace("<", "&lt;")
                                .replace(">", "&gt;"))

                table_data = [[Paragraph(pdf_text(heading), cell_style) for heading in headings]]
                table_data.extend([
                    [Paragraph(pdf_text(value), cell_style) for value in record]
                    for record in export_records
                ])
                column_sizes = (0.72, 1.12, 0.88, 0.78, 1.12,
                                0.62, 0.58, 0.65, 0.72, 0.95)
                table = Table(
                    table_data,
                    colWidths=[size * inch for size in column_sizes],
                    repeatRows=1,
                )
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5597")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#A6A6A6")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EAF0F8")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                document = SimpleDocTemplate(
                    pdf_path, pagesize=landscape(letter),
                    leftMargin=0.25 * inch, rightMargin=0.25 * inch,
                    topMargin=0.35 * inch, bottomMargin=0.35 * inch,
                    title=report_title,
                )
                document.build([
                    Paragraph(pdf_text(report_title), styles["Title"]),
                    Paragraph(f"Total records: {len(export_records)}", styles["Normal"]),
                    table,
                ])

            def print_all_records():
                if not records:
                    messagebox.showinfo("Print Customer Records", "No customer records to print.", parent=view)
                    return
                try:
                    with tempfile.NamedTemporaryFile(
                        prefix="customer_records_", suffix=".pdf", delete=False
                    ) as pdf_file:
                        pdf_path = pdf_file.name
                    build_customer_records_pdf(pdf_path)
                    if platform.system() == "Windows":
                        os.startfile(pdf_path)
                    messagebox.showinfo(
                        "Customer Records Printed",
                        f"Customer record report created and opened: {pdf_path}",
                        parent=view,
                    )
                except Exception as exc:
                    messagebox.showerror("Print Failed", str(exc), parent=view)

            def export_all_records_pdf():
                if not records:
                    messagebox.showinfo("Export Customer Records", "No customer records to export.", parent=view)
                    return
                pdf_path = filedialog.asksaveasfilename(
                    parent=view,
                    title="Export All Customer Records as PDF",
                    defaultextension=".pdf",
                    initialfile="all_customer_records.pdf",
                    filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
                )
                if not pdf_path:
                    return
                try:
                    build_customer_records_pdf(pdf_path)
                    messagebox.showinfo(
                        "PDF Exported",
                        f"All customer records exported to:\n{pdf_path}",
                        parent=view,
                    )
                except Exception as exc:
                    messagebox.showerror("Export Failed", str(exc), parent=view)

            def export_customer_records_pdf():
                customer_id = search_entry.get().strip()
                if customer_id:
                    export_records = [
                        record for record in records
                        if str(record[0] or "").strip().casefold() == customer_id.casefold()
                    ]
                    if not export_records:
                        messagebox.showinfo(
                            "Export Customer Records",
                            f"No records found for customer ID {customer_id}.",
                            parent=view,
                        )
                        return
                    report_title = f"Customer Records - {customer_id}"
                    initialfile = f"customer_{customer_id}_records.pdf"
                else:
                    export_records = records
                    report_title = "All Customer Records"
                    initialfile = "all_customer_records.pdf"
                if not export_records:
                    messagebox.showinfo(
                        "Export Customer Records", "No customer records to export.", parent=view
                    )
                    return
                pdf_path = filedialog.asksaveasfilename(
                    parent=view,
                    title="Save Customer Records as PDF",
                    defaultextension=".pdf",
                    initialfile=initialfile,
                    filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
                )
                if not pdf_path:
                    return
                try:
                    build_customer_records_pdf(pdf_path, export_records, report_title)
                    messagebox.showinfo(
                        "PDF Exported", f"Customer records exported to:\n{pdf_path}", parent=view
                    )
                except Exception as exc:
                    messagebox.showerror("Export Failed", str(exc), parent=view)

            tk.Button(
                search_bar, text="Save PDF", command=export_customer_records_pdf
            ).pack(side="left", padx=4)

            print_buttons = tk.Frame(view)
            print_buttons.pack(pady=(0, 10), fill="x", padx=10)

            menu_columns = 4
            for column in range(menu_columns):
                print_buttons.columnconfigure(column, weight=1)

            menu_actions = (
                ("Receive Payment", 16, receive_payment),
                ("Update Record", 16, edit_selected_record),
                ("View Full-Size Item Image", 24, view_full_size_item_image),
                ("Print All Records", 18, print_all_records),
                ("Export as PDF", 16, export_all_records_pdf),
                ("Close", 12, view.destroy),
            )
            for index, (text, width, command) in enumerate(menu_actions):
                row, column = divmod(index, menu_columns)
                tk.Button(
                    print_buttons,
                    text=text,
                    width=width,
                    command=command,
                ).grid(row=row, column=column, padx=5, pady=(0, 5), sticky="ew")

        # Remove the old upper-right balance label and show the overall total
        # in the center of the balance area, between the two customer balances.
        for widget in form.grid_slaves(row=0, column=2):
            widget.grid_forget()

        balance_row = tk.Frame(window)
        balance_row.pack(pady=(8, 0), fill="x")
        balance_row.columnconfigure(0, weight=1)
        balance_row.columnconfigure(1, weight=1)
        balance_row.columnconfigure(2, weight=1)
        total_label = tk.Label(balance_row, text="Total Balance: —")
        total_label.grid(row=0, column=0, padx=(10, 5), sticky="e")
        try:
            with sqlite3.connect("users.db") as conn:
                overall_total = conn.execute(
                    "SELECT COALESCE(SUM(CAST(charge_amount AS REAL)), 0) "
                    "FROM accounts_receivable"
                ).fetchone()[0]
        except sqlite3.Error:
            overall_total = 0
        overall_label = tk.Label(
            balance_row,
            text=f"Overall Total: {float(overall_total or 0):,.2f}",
            fg="dark red",
        )
        overall_label.grid(row=0, column=2, padx=5, sticky="n")
        remaining_label = tk.Label(balance_row, text="Remaining Balance: —")
        remaining_label.grid(row=0, column=1, padx=(5, 10), sticky="w")
        buttons = tk.Frame(window)
        buttons.pack(pady=10)
        tk.Button(buttons, text="Save / Update", width=16, command=save_customer).grid(row=0, column=0, padx=5)
        tk.Button(buttons, text="View All", width=16, command=view_all_customer_records).grid(row=0, column=1, padx=5)
        tk.Button(buttons, text="Delete", width=16, command=delete_customer).grid(row=0, column=3, padx=5)

        def save_all_receipts_as_pdf():
            """Export every persisted receipt to one A4 PDF bundle.

            This provides a readable 2026 Philippine e-receipt/e-invoice copy,
            but official BIR e-invoice compliance still requires the taxpayer's
            approved system/permit, transmission credentials, and current BIR rules.
            """
            pdf_path = filedialog.asksaveasfilename(
                parent=window,
                title="Save All 2026 Philippine eBIR Receipts as PDF",
                defaultextension=".pdf",
                initialfile=f"all_eBIR_receipts_{datetime.now().strftime('%Y')}.pdf",
                filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
            )
            if not pdf_path:
                return

            try:
                initialize_receipt_ledger("users.db")
                with sqlite3.connect("users.db", timeout=30) as conn:
                    rows = conn.execute("""
                        SELECT id, receipt_no, document_type, business_tin, business_type,
                               issue_date, customer_name, customer_tin, total_amount,
                               payload, receipt_hash, status, void_reason, created_by
                        FROM bir_receipts
                        ORDER BY issue_date ASC, id ASC
                    """).fetchall()

                if not rows:
                    messagebox.showinfo("No Receipts", "There are no issued receipts to export.", parent=window)
                    return

                try:
                    from reportlab.lib import colors
                    from reportlab.lib.pagesizes import A4
                    from reportlab.lib.styles import getSampleStyleSheet
                    from reportlab.lib.units import mm
                    from reportlab.platypus import (
                        Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
                    )
                except ImportError:
                    import sys
                    messagebox.showinfo(
                        "Installing ReportLab",
                        "ReportLab is required for PDF export. Installing it now.",
                        parent=window,
                    )
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "reportlab"])
                    from reportlab.lib import colors
                    from reportlab.lib.pagesizes import A4
                    from reportlab.lib.styles import getSampleStyleSheet
                    from reportlab.lib.units import mm
                    from reportlab.platypus import (
                        Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
                    )

                styles = getSampleStyleSheet()

                def html(value):
                    return str(value if value is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

                def money(value):
                    try:
                        return f"PHP {_receipt_decimal(value):,.2f}"
                    except (ValueError, TypeError):
                        return "PHP 0.00"

                registration = {
                    "authority_number": os.environ.get("BIR_AUTHORITY_NUMBER", ""),
                    "authority_date": os.environ.get("BIR_AUTHORITY_DATE", ""),
                    "accreditation_number": os.environ.get("BIR_ACCREDITATION_NUMBER", ""),
                    "machine_serial_number": os.environ.get("BIR_MACHINE_SERIAL_NUMBER", ""),
                    "software_name": os.environ.get("BIR_SOFTWARE_NAME", "FAL System"),
                }

                story = [
                    Paragraph("PHILIPPINE ELECTRONIC RECEIPT / INVOICE EXPORT", styles["Title"]),
                    Paragraph(f"Export year: {datetime.now().year}", styles["Heading2"]),
                    Paragraph(f"Total receipts: {len(rows)}", styles["Normal"]),
                    Spacer(1, 4 * mm),
                    Paragraph(
                        "Electronic copy only. This PDF is not self-certifying BIR compliance. "
                        "The taxpayer must use its approved BIR registration, permit/accreditation details, "
                        "current 2026 e-invoice/e-receipt rules, and official eBIR transmission configuration.",
                        styles["BodyText"],
                    ),
                    Spacer(1, 5 * mm),
                ]

                for index, row in enumerate(rows):
                    (
                        receipt_id, receipt_no, document_type, business_tin, business_type,
                        issue_date, customer_name, customer_tin, total_amount,
                        payload_text, receipt_hash, status, void_reason, created_by,
                    ) = row
                    try:
                        payload = json.loads(payload_text or "{}")
                    except (json.JSONDecodeError, TypeError):
                        payload = {}

                    document_type_text = str(document_type or payload.get("document_type", "SALES_INVOICE")).replace("_", " ").upper()
                    header_rows = [
                        ("Receipt/Invoice No.", receipt_no),
                        ("Document Type", document_type_text),
                        ("Status", status),
                        ("Issue Date / Time", issue_date),
                        ("Business Name", payload.get("business_name", "-")),
                        ("Business Address", payload.get("business_address", "-")),
                        ("TIN", business_tin),
                        ("RDO", payload.get("rdo_code", "-")),
                        ("Business Type", business_type),
                        ("Customer", customer_name),
                        ("Customer TIN", customer_tin or "Not provided"),
                        ("Customer Address", payload.get("customer_address", "-")),
                        ("Business Style", payload.get("customer_business_style", "-")),
                        ("Payment Method", payload.get("payment_method", "-")),
                        ("Cashier", created_by),
                        ("BIR Authority/Permit", registration["authority_number"] or "Not configured"),
                        ("Authority Date", registration["authority_date"] or "Not configured"),
                        ("Accreditation No.", registration["accreditation_number"] or "Not configured"),
                        ("Machine/Serial No.", registration["machine_serial_number"] or "Not configured"),
                        ("POS Software", registration["software_name"] or "Not configured"),
                        ("Integrity Hash (SHA-256)", receipt_hash),
                    ]
                    if void_reason:
                        header_rows.append(("Void Reason", void_reason))

                    header_table = Table(
                        [[Paragraph(html(label), styles["BodyText"]),
                          Paragraph(html(value), styles["BodyText"])] for label, value in header_rows],
                        colWidths=[45 * mm, 115 * mm],
                    )
                    header_table.setStyle(TableStyle([
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F2F2F2")),
                        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]))

                    item_rows = [["Description", "Qty", "Unit Price", "Discount", "Amount"]]
                    items = payload.get("items", []) if isinstance(payload, dict) else []
                    if not isinstance(items, list):
                        items = []
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        item_rows.append([
                            html(item.get("description", "Item")),
                            html(item.get("qty", "0")),
                            html(money(item.get("unit_price", 0))),
                            html(money(item.get("discount", 0))),
                            html(money(item.get("amount", 0))),
                        ])
                    if len(item_rows) == 1:
                        item_rows.append(["No item detail stored", "-", "-", "-", money(total_amount)])

                    item_table = Table(item_rows, repeatRows=1,
                                       colWidths=[65 * mm, 15 * mm, 30 * mm, 25 * mm, 25 * mm])
                    item_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]))

                    totals = [
                        ("VATable sales", payload.get("vatable_sales", "0")),
                        ("VAT-exempt sales", payload.get("vat_exempt_sales", "0")),
                        ("Zero-rated sales", payload.get("zero_rated_sales", "0")),
                        ("VAT amount", payload.get("vat_amount", "0")),
                        ("Percentage tax", payload.get("percentage_tax", "0")),
                        ("TOTAL", total_amount),
                    ]
                    total_table = Table([[html(label), html(money(value))] for label, value in totals],
                                        colWidths=[125 * mm, 35 * mm])
                    total_table.setStyle(TableStyle([
                        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
                    ]))

                    story.extend([
                        Paragraph(f"RECEIPT {index + 1} OF {len(rows)}", styles["Heading1"]),
                        header_table,
                        Spacer(1, 4 * mm),
                        item_table,
                        Spacer(1, 4 * mm),
                        total_table,
                    ])
                    if index != len(rows) - 1:
                        story.append(PageBreak())

                document = SimpleDocTemplate(
                    pdf_path,
                    pagesize=A4,
                    leftMargin=20 * mm,
                    rightMargin=20 * mm,
                    topMargin=15 * mm,
                    bottomMargin=15 * mm,
                    title="All 2026 Philippine eBIR Receipts",
                )
                document.build(story)
                messagebox.showinfo(
                    "PDF Saved",
                    f"Saved {len(rows)} receipt(s) to:\n{pdf_path}",
                    parent=window,
                )
            except (sqlite3.Error, OSError, RuntimeError, subprocess.SubprocessError) as exc:
                messagebox.showerror("PDF Export Failed", str(exc), parent=window)

        tk.Button(buttons, text="Save All Receipts PDF", width=22,
                  command=save_all_receipts_as_pdf).grid(row=1, column=1, pady=(5, 0), padx=5)
        tk.Button(buttons, text="Close", width=12, command=window.destroy).grid(row=1, column=0, pady=(5, 0), padx=5)

    # Keep the plural name available for existing callbacks that reference it.
    open_customer_records_window = open_customer_record_window
    root.open_customer_record_window = open_customer_record_window

    def initialize_attendance_database(database="users.db"):
        """Create the employee attendance table used by QR time-in/time-out."""
        with sqlite3.connect(database, timeout=30) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS attendance_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id TEXT NOT NOT NULL,
                    employee_name TEXT NOT NULL DEFAULT '',
                    time_in TEXT NOT NULL,
                    time_out TEXT,
                    status TEXT NOT NULL DEFAULT 'IN',
                    recorded_at TEXT NOT NULL
                )
            """)
        return True

    def resolve_employee_from_qr(qr_value, database="users.db"):
        """Return (employee_id, employee_name) from plain or JSON QR values."""
        value = str(qr_value or "").strip()
        if not value:
            raise ValueError("Scan or enter an employee QR code.")

        employee_id = value
        if value.upper().startswith("EMPLOYEE:"):
            employee_id = value.split(":", 1)[1].strip()
        else:
            try:
                import json
                payload = json.loads(value)
                if isinstance(payload, dict):
                    employee_id = str(
                        payload.get("employee_id")
                        or payload.get("employeeId")
                        or payload.get("id")
                        or ""
                    ).strip()
            except (json.JSONDecodeError, ValueError, TypeError):
                pass

        if not employee_id:
            raise ValueError("The QR code does not contain an employee ID.")

        employee_name = employee_id
        with sqlite3.connect(database, timeout=30) as conn:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "employee_id" not in columns:
                raise ValueError("Employee ID is not configured in the users table.")
            name_column = next(
                (column for column in ("name", "full_name", "employee_name", "username") if column in columns),
                None,
            )
            if name_column:
                row = conn.execute(
                    f'SELECT "{name_column}" FROM users WHERE TRIM(COALESCE(employee_id, ""))=? LIMIT 1',
                    (employee_id,),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT 1 FROM users WHERE TRIM(COALESCE(employee_id, ''))=? LIMIT 1",
                    (employee_id,),
                ).fetchone()
            if row is None:
                raise ValueError(f"Employee ID {employee_id} was not found.")
            if name_column:
                employee_name = str(row[0] or employee_id).strip()
        return employee_id, employee_name

    def open_qr_attendance_window(parent=None):
        """Open camera/manual QR attendance for employee time-in and time-out."""
        initialize_attendance_database()
        window = tk.Toplevel(parent or root)
        window.title("QR Attendance - Time In / Time Out")
        window.geometry("520x420")
        window.resizable(False, False)
        window.transient(parent or root)

        tk.Label(window, text="QR Employee Attendance", font=("Segoe UI", 16, "bold")).pack(pady=(14, 8))
        tk.Label(window, text="Scan employee QR or enter Employee ID:").pack()
        qr_entry = tk.Entry(window, width=42, font=("Segoe UI", 11))
        qr_entry.pack(pady=8)
        qr_entry.focus_set()

        status = tk.Label(window, text="Ready", fg="#555555", wraplength=470, justify="center")
        status.pack(pady=8)

        preview = tk.Label(window, text="Camera preview will appear here", width=50, height=10,
                           bg="#1E1E1E", fg="white")
        preview.pack(pady=8)

        camera = {"object": None, "photo": None}

        def stop_camera():
            if camera["object"] is not None:
                try:
                    camera["object"].release()
                except Exception:
                    pass
                camera["object"] = None
            status.config(text="Camera stopped.", fg="#555555")

        def get_active_employee_id():
            """Find the employee currently signed in to the application."""
            candidates = (
                getattr(root, "current_employee_id", None),
                getattr(root, "logged_in_employee_id", None),
                getattr(root, "logged_employee_id", None),
                getattr(root, "employee_id", None),
                getattr(root, "current_user_id", None),
                getattr(root, "logged_in_user_id", None),
                getattr(root, "user_id", None),
            )
            for candidate in candidates:
                if candidate:
                    return str(candidate).strip()

            for name in (
                "current_user", "logged_in_user", "current_staff", "active_user",
                "logged_user", "current_employee",
            ):
                candidate = getattr(root, name, None)
                if isinstance(candidate, dict):
                    for key in (
                        "employee_id", "employeeId", "staff_id", "user_id", "id",
                        "username", "name",
                    ):
                        if candidate.get(key):
                            return str(candidate[key]).strip()
                elif candidate:
                    return str(candidate).strip()
            return ""

        def is_active_user_admin():
            """Check whether the signed-in user has an administrator role."""
            if getattr(root, "is_admin", False) is True:
                return True

            role_names = ("role", "user_role", "account_type", "access_level", "position")
            user_names = (
                "current_user", "logged_in_user", "current_staff", "active_user",
                "logged_user", "current_employee",
            )
            for name in role_names:
                value = getattr(root, name, None)
                if str(value or "").strip().lower() in ("admin", "administrator", "superadmin", "super admin"):
                    return True
            for name in user_names:
                candidate = getattr(root, name, None)
                if isinstance(candidate, dict):
                    if candidate.get("is_admin") in (True, 1, "1", "true", "yes"):
                        return True
                    if any(
                        str(candidate.get(key, "")).strip().lower()
                        in ("admin", "administrator", "superadmin", "super admin")
                        for key in role_names
                    ):
                        return True

            active_id = get_active_employee_id().strip().lower()
            if not active_id:
                return False
            with sqlite3.connect("users.db", timeout=30) as conn:
                columns = {row[1].lower(): row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
                role_columns = [columns[name] for name in role_names if name in columns]
                identity_columns = [
                    columns[name] for name in ("employee_id", "username", "name", "full_name", "employee_name")
                    if name in columns
                ]
                if not role_columns or not identity_columns:
                    return False
                selected = list(dict.fromkeys(role_columns + identity_columns + ([columns["is_admin"]] if "is_admin" in columns else [])))
                rows = conn.execute(
                    "SELECT " + ", ".join(f'"{column}"' for column in selected) + " FROM users"
                ).fetchall()
            for values in rows:
                record = dict(zip(selected, values))
                matches_user = any(str(record.get(column) or "").strip().lower() == active_id for column in identity_columns)
                if not matches_user:
                    continue
                if any(str(record.get(column) or "").strip().lower() in ("admin", "administrator", "superadmin", "super admin") for column in role_columns):
                    return True
                if "is_admin" in columns and str(record.get(columns["is_admin"]) or "").strip().lower() in ("1", "true", "yes", "admin"):
                    return True
            return False

        def verify_admin_password(password):
            """Verify a password against an administrator account in users.db."""
            entered = str(password or "")
            if not entered:
                return False

            with sqlite3.connect("users.db", timeout=30) as conn:
                columns = {row[1].lower(): row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
                password_columns = [
                    columns[name] for name in (
                        "password_hash", "password", "admin_password", "passcode", "pin"
                    ) if name in columns
                ]
                if not password_columns:
                    return False

                role_columns = [
                    columns[name] for name in (
                        "role", "user_role", "account_type", "access_level", "position", "is_admin"
                    ) if name in columns
                ]
                identity_columns = [
                    columns[name] for name in ("username", "name", "full_name", "employee_name", "employee_id")
                    if name in columns
                ]

                selected_columns = list(dict.fromkeys(password_columns + role_columns + identity_columns))
                quoted = ", ".join(f'"{column}"' for column in selected_columns)
                rows = conn.execute(f"SELECT {quoted} FROM users").fetchall()

            def password_matches(stored):
                stored_text = str(stored or "")
                if stored_text == entered:
                    return True
                lower = stored_text.lower()
                return lower in {
                    hashlib.sha256(entered.encode()).hexdigest(),
                    hashlib.sha1(entered.encode()).hexdigest(),
                    hashlib.md5(entered.encode()).hexdigest(),
                }

            for values in rows:
                row = dict(zip(selected_columns, values))
                is_admin = False
                for column in role_columns:
                    value = str(row.get(column, "")).strip().lower()
                    if column.lower() == "is_admin":
                        is_admin = value in ("1", "true", "yes", "admin")
                    elif value in ("admin", "administrator", "superadmin", "super admin"):
                        is_admin = True
                    elif value.startswith("admin"):
                        is_admin = True
                if not is_admin:
                    for column in identity_columns:
                        value = str(row.get(column, "")).strip().lower()
                        if value in ("admin", "administrator", "superadmin"):
                            is_admin = True
                if is_admin:
                    if any(password_matches(row.get(column)) for column in password_columns):
                        return True
            return False

        def process_attendance(qr_value=None):
            value = qr_entry.get().strip() if qr_value is None else str(qr_value).strip()
            try:
                employee_id, employee_name = resolve_employee_from_qr(value)

                active_employee_id = get_active_employee_id()
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with sqlite3.connect("users.db", timeout=30) as conn:
                    open_log = conn.execute("""
                        SELECT id FROM attendance_logs
                        WHERE employee_id=? AND time_out IS NULL
                        ORDER BY id DESC LIMIT 1
                    """, (employee_id,)).fetchone()
                    # A different staff member needs admin approval only when
                    # starting a shift; allow that staff member to time out normally.
                    if not open_log and not is_active_user_admin() and (
                        not active_employee_id
                        or active_employee_id.strip().lower() != employee_id.strip().lower()
                    ):
                        admin_password = simpledialog.askstring(
                            "Administrator Authorization",
                            f"This QR is for another staff member ({employee_name}).\nEnter admin password to record time in:",
                            parent=window,
                            show="*",
                        )
                        if admin_password is None:
                            status.config(text="Attendance cancelled: admin authorization required.", fg="#C62828")
                            return
                        if not verify_admin_password(admin_password):
                            status.config(text="Attendance denied: invalid admin password.", fg="#C62828")
                            return

                    if open_log:
                        conn.execute("""
                            UPDATE attendance_logs
                            SET time_out=?, status='OUT', recorded_at=?
                            WHERE id=?
                        """, (now, now, open_log[0]))
                        action = "TIME OUT"
                    else:
                        conn.execute("""
                            INSERT INTO attendance_logs
                            (employee_id, employee_name, time_in, time_out, status, recorded_at)
                            VALUES (?, ?, ?, NULL, 'IN', ?)
                        """, (employee_id, employee_name, now, now))
                        action = "TIME IN"
                qr_entry.delete(0, tk.END)
                status.config(
                    text=f"{action} recorded: {employee_name} ({employee_id}) at {now}",
                    fg="#1976D2",
                )
                qr_entry.focus_set()
            except (sqlite3.Error, ValueError) as exc:
                status.config(text=str(exc), fg="#C62828")

        def camera_loop():
            capture = camera["object"]
            if capture is None:
                return
            try:
                import cv2
                ok, frame = capture.read()
                if not ok:
                    window.after(100, camera_loop)
                    return

                qr_text, points, _ = cv2.QRCodeDetector().detectAndDecode(frame)
                if qr_text:
                    capture.release()
                    camera["object"] = None
                    qr_entry.delete(0, tk.END)
                    qr_entry.insert(0, qr_text)
                    status.config(text="QR detected. Processing attendance...", fg="#1976D2")
                    process_attendance(qr_text)
                    return

                if Image is not None and ImageTk is not None:
                    from PIL import Image as PILImage
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_image = PILImage.fromarray(frame)
                    pil_image.thumbnail((470, 220))
                    camera["photo"] = ImageTk.PhotoImage(pil_image)
                    preview.configure(image=camera["photo"], text="")
            except Exception as exc:
                stop_camera()
                status.config(text=f"Camera error: {exc}", fg="#C62828")
                return
            window.after(100, camera_loop)

        def start_camera():
            if camera["object"] is not None:
                stop_camera()
                return
            try:
                import cv2
            except ImportError:
                status.config(text="Camera requires opencv-python. Install with: pip install opencv-python", fg="#C62828")
                return
            capture = cv2.VideoCapture(0)
            if not capture.isOpened():
                capture.release()
                status.config(text="No camera was found.", fg="#C62828")
                return
            camera["object"] = capture
            status.config(text="Scanning camera for employee QR...", fg="#1976D2")
            camera_loop()

        def show_today_attendance():
            today = datetime.now().strftime("%Y-%m-%d")
            view = tk.Toplevel(window)
            view.title("Today's Attendance")
            view.geometry("620x360")
            view.transient(window)
            columns = ("employee_id", "employee_name", "time_in", "time_out", "status")
            tree = ttk.Treeview(view, columns=columns, show="headings")
            headings = ("Employee ID", "Name", "Time In", "Time Out", "Status")
            widths = (100, 190, 140, 140, 70)
            for column, heading, width in zip(columns, headings, widths):
                tree.heading(column, text=heading)
                tree.column(column, width=width, anchor="w")
            tree.pack(fill="both", expand=True, padx=10, pady=10)
            with sqlite3.connect("users.db") as conn:
                rows = conn.execute("""
                    SELECT employee_id, employee_name, time_in, time_out, status
                    FROM attendance_logs
                    WHERE substr(time_in, 1, 10)=?
                    ORDER BY id DESC
                """, (today,)).fetchall()
            for row in rows:
                tree.insert("", tk.END, values=(row[0], row[1], row[2], row[3] or "—", row[4]))
            tk.Button(view, text="Close", command=view.destroy).pack(pady=(0, 10))

        qr_entry.bind("<Return>", lambda _event: process_attendance())

        def press_focused_button(_event):
            """Activate the button currently reached with Tab when Enter is pressed."""
            focused = window.focus_get()
            if isinstance(focused, tk.Button):
                focused.invoke()
                return "break"
            return None

        window.bind("<Return>", press_focused_button)

        buttons = tk.Frame(window)
        buttons.pack(pady=6)
        tk.Button(buttons, text="Start / Stop Camera", width=18, command=start_camera).grid(row=0, column=0, padx=5)
        tk.Button(buttons, text="Time In / Out", width=15, command=process_attendance).grid(row=0, column=1, padx=5)
        tk.Button(window, text="View Today's Attendance", width=35, command=show_today_attendance).pack(pady=6)

        def close_window():
            try:
                stop_camera()
            finally:
                window.destroy()

        tk.Button(window, text="Close", width=12, command=close_window).pack(pady=4)
        window.protocol("WM_DELETE_WINDOW", close_window)
        return window

    root.open_qr_attendance_window = open_qr_attendance_window


    # FALPOS application branding.
    root.title("FALPOS Systems")
    try:
        falpos_icon = tk.PhotoImage(file=r"C:\python Fal system Files _PY\FALPOS LOGO.png")
        root.iconphoto(True, falpos_icon)
        root.falpos_icon = falpos_icon
    except (OSError, tk.TclError):
        pass


    if hasattr(root, 'menu'):
        ar_menu = tk.Menu(root.menu, tearoff=0)
        ar_menu.add_command(label="Add Customer to AR", command=prompt_and_save_customer)
        ar_menu.add_command(label="Customer Record", command=open_customer_record_window)

        attendance_menu = tk.Menu(root.menu, tearoff=0)
        attendance_menu.add_command(label="QR Time In / Time Out", command=open_qr_attendance_window)

        application_menus = (
            ("Accounts Receivable", ar_menu),
            ("Attendance", attendance_menu),
        )
        for label, menu in application_menus:
            insert_index = tk.END
            end_index = root.menu.index(tk.END)
            if end_index is not None:
                insert_index = end_index
                for index in range(end_index + 1):
                    if root.menu.type(index) != "cascade":
                        continue
                    existing_label = root.menu.entrycget(index, "label")
                    if existing_label.lower() > label.lower():
                        insert_index = index
                        break
            root.menu.insert_cascade(insert_index, label=label, menu=menu)
    root.mainloop()