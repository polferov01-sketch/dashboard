PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS objects (
    id INTEGER PRIMARY KEY,
    parent_id INTEGER NULL,
    name TEXT NULL,
    designation TEXT NULL,
    organization TEXT NULL,
    CONSTRAINT fk_objects_parent
        FOREIGN KEY (parent_id)
        REFERENCES objects(id)
        ON DELETE SET NULL,
    CONSTRAINT chk_objects_not_own_parent
        CHECK (parent_id IS NULL OR parent_id <> id)
);

CREATE INDEX IF NOT EXISTS idx_objects_parent_id
    ON objects(parent_id);

CREATE TABLE IF NOT EXISTS object_attributes (
    id INTEGER PRIMARY KEY,
    object_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    value TEXT NOT NULL,
    CONSTRAINT fk_attributes_object
        FOREIGN KEY (object_id)
        REFERENCES objects(id)
        ON DELETE CASCADE,
    CONSTRAINT uq_object_attribute_name
        UNIQUE (object_id, name),
    CONSTRAINT chk_attribute_name_not_empty
        CHECK (length(trim(name)) > 0),
    CONSTRAINT chk_attribute_value_not_empty
        CHECK (length(trim(value)) > 0)
);

CREATE TRIGGER IF NOT EXISTS trg_objects_prevent_cycle
BEFORE UPDATE OF parent_id ON objects
WHEN NEW.parent_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Object cannot be its own parent')
    WHERE NEW.parent_id = NEW.id;

    SELECT RAISE(ABORT, 'Circular object hierarchy')
    WHERE NEW.parent_id IN (
        WITH RECURSIVE descendants(id) AS (
            SELECT id
            FROM objects
            WHERE parent_id = OLD.id
            UNION ALL
            SELECT o.id
            FROM objects AS o
            INNER JOIN descendants AS d
                ON o.parent_id = d.id
        )
        SELECT id FROM descendants
    );
END;
