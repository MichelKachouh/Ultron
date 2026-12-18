from PySide6.QtCore import QAbstractListModel, QByteArray, QModelIndex, Qt


class DictListModel(QAbstractListModel):
    def __init__(self, roles, parent=None):
        super().__init__(parent)
        self._items = []
        self._roles = {Qt.UserRole + index + 1: name.encode() for index, name in enumerate(roles)}

    def roleNames(self):
        return {key: QByteArray(value) for key, value in self._roles.items()}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._items)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        name = self._roles.get(role)
        return self._items[index.row()].get(name.decode()) if name else None

    def reset_items(self, items):
        self.beginResetModel()
        self._items = [dict(item) for item in items]
        self.endResetModel()

    def append(self, item):
        row = len(self._items)
        self.beginInsertRows(QModelIndex(), row, row)
        self._items.append(dict(item))
        self.endInsertRows()

    def update_last(self, **values):
        if not self._items:
            return
        self._items[-1].update(values)
        index = self.index(len(self._items) - 1)
        self.dataChanged.emit(index, index, list(self._roles))

    @property
    def items(self):
        return self._items
