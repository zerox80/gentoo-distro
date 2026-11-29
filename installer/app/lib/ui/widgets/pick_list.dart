import 'package:material_ui/material_ui.dart';

import '../theme.dart';

/// A long list to pick one entry from (languages, layouts, zones). Rows have
/// one height, so the list can open at the entry that is selected.
class PickList<T> extends StatefulWidget {
  const PickList({
    super.key,
    required this.items,
    required this.selected,
    required this.title,
    required this.onSelect,
    this.subtitle,
    this.trailing,
    this.header,
    this.extent = 62,
    this.emptyText,
    this.semanticLabel,
  });

  final List<T> items;
  final bool Function(T item) selected;
  final String Function(T item) title;
  final String? Function(T item)? subtitle;
  final String? Function(T item)? trailing;
  final ValueChanged<T> onSelect;
  final List<Widget>? header;
  final double extent;
  final String? emptyText;
  final String? semanticLabel;

  @override
  State<PickList<T>> createState() => _PickListState<T>();
}

class _PickListState<T> extends State<PickList<T>> {
  late final ScrollController _scroll;

  @override
  void initState() {
    super.initState();
    final index = widget.items.indexWhere(widget.selected);
    _scroll = ScrollController(initialScrollOffset: index > 2 ? (index - 2) * widget.extent : 0);
  }

  @override
  void didUpdateWidget(PickList<T> old) {
    super.didUpdateWidget(old);
    if (old.items.length != widget.items.length && _scroll.hasClients) _scroll.jumpTo(0);
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    if (widget.items.isEmpty && widget.emptyText != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(widget.emptyText!, style: theme.textTheme.bodyLarge?.copyWith(color: palette.muted)),
        ),
      );
    }
    return Container(
      decoration: BoxDecoration(
        color: palette.card,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: palette.outline),
      ),
      clipBehavior: Clip.antiAlias,
      child: Semantics(
        label: widget.semanticLabel,
        child: Scrollbar(
          controller: _scroll,
          child: ListView.builder(
            controller: _scroll,
            itemExtent: widget.extent,
            itemCount: widget.items.length,
            itemBuilder: (context, index) {
              final item = widget.items[index];
              final selected = widget.selected(item);
              final subtitle = widget.subtitle?.call(item);
              final trailing = widget.trailing?.call(item);
              return Semantics(
                selected: selected,
                inMutuallyExclusiveGroup: true,
                button: true,
                child: Material(
                  color: selected ? theme.colorScheme.primary.withValues(alpha: 0.10) : Colors.transparent,
                  child: InkWell(
                    onTap: () => widget.onSelect(item),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      decoration: BoxDecoration(
                        border: index == widget.items.length - 1
                            ? null
                            : Border(bottom: BorderSide(color: palette.outline.withValues(alpha: 0.6))),
                      ),
                      child: Row(children: [
                        Expanded(
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                widget.title(item),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: theme.textTheme.bodyLarge?.copyWith(
                                  fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
                                  height: 1.25,
                                ),
                              ),
                              if (subtitle != null && subtitle.isNotEmpty)
                                Text(
                                  subtitle,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: theme.textTheme.bodySmall?.copyWith(color: palette.muted, height: 1.3),
                                ),
                            ],
                          ),
                        ),
                        if (trailing != null && trailing.isNotEmpty) ...[
                          const SizedBox(width: 12),
                          Text(trailing, style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
                        ],
                        const SizedBox(width: 10),
                        SizedBox(
                          width: 22,
                          child: selected ? Icon(Icons.check_rounded, color: theme.colorScheme.primary) : null,
                        ),
                      ]),
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }
}
