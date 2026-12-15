"""Private inputs for a single qualification of an owned TargetModel."""


class ProjectInputs:
    """Keep the original document order, followed by any plan projections.

    The decoded values are read only by native selectors. Providers receive
    their own snapshots and record readers still use the original bytes.
    """

    def __init__(self, model):
        from ..migration.model_inputs import records

        self.model = model
        self.records = records(model)
        self.state = {}
        self.documents = {}
        self.native = {}
        by_path = {d.path: d for d in model.documents}
        for record in self.records:
            value = record.data
            identity = value['id']
            self.state[identity] = value
            # Markdown entries share a carrier and are not physical JSON inputs.
            if record.path in by_path:
                document = by_path[record.path]
                self.documents[identity] = document
                if record.storage_class == 'current':
                    self.native[identity] = document

    def native_documents(self, kind):
        return (doc for identity, doc in self.native.items()
                if self.state[identity]['artifact_type'] == kind)
