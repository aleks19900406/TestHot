# User interface tree XML description (V0.1)

## 1. Purpose

The purpose of user interface (UI) tree description is to describe each view of the UI.

## 2. Tags

Tags, that are used to describe the user interface tree are:

1. **<root\>**: Single **root** tag of the XML file.
2. **<tree\>**: Direct child of the **root**. They represent UI **trees**.
3. **<node\>**: Represents a **node** of a **tree**. It is direct child of either another **node** or a **tree**.
4. **<event\>**: Direct child of the **node**. Defines an **event** that may happen when the parent **node** is active.
5. **<subtree\>**: Represents a subtree from another file.


### Root

#### Description

**Root** is  a parent to all trees that are model and/or brand dependent

> TODO: Add some tag properties that are valid for the whole file

### Tree

#### Description

**Tree** is used to describe different trees, when they vary depending on product model or brand.

#### Usage

**Tree** is used strictly as a child of a root tag.

#### Properties

* **model** - contains "-" delimited models that the tree describes.
  Each listed model must be supported and implemented by the python device model.
* **brand** - contains "-" delimited brands that the tree describes.
  Each listed brand must be supported and implemented by the python device model.

### Node

#### Description

**Node** represents a view in a tree it is a part of.

#### Usage

**Node** is used as a building tree element.
Inside a tree, there must be single node, named **root**. It is a virtual parent of the whole tree, and from this point forward in this section we will refer to it as **root node**.

#### Properties

* **name** - mandatory property that defines a node name.
  For now it is used to serve as the key to find an appropriate string of the view - may change in future.
* **view** - defines the corresponding view of the node.
  Views are inherited from parents if not implemented in all nodes.
  It is not mandatory for the root node to implement a view. In that case, all of it's children must implement it.
  If root node implements a view, then it is not mandatory for it's children to implement it.
* **content** - optional property, that defines a branch, which is located in another file.
  Possible *content* values are:
  * *"recipes"* - auto cooking tree will be inserted
  * *"languages"* - language tree will be inserted
  * *"xml"* - on-going branch will be inserted from external xml file.
    > In that case, property file becomes mandatory
* **file** - mandatory if a content property is set and equal to *xml*.
  It's value must be a relative path to another xml tree file, starting from *documentation root* as defined in python *doc* package.
  The linked xml must be formated using the rules, described in this document.

### Event

#### Description

**Event** represents an event and it's effects on the current node.

#### Usage

**Event** can be a child of any node. It defines node's behavior.

#### Properties

* **input** - mandatory property that defines the connection of the node to the device controlling interface.
  Possible *input* values if supported by UI are:
  * *"encoder"* - refers to UI encoder
  * *"touch"* - refers to UI touch buttons
  * *"selector"* - refers to UI selector
  * *"screen"* - refers to UI touch screen
  * *"time"* - refers to the time lapsed from node activation
  * *"noglobal"* - tells the parser not to use global events for the node, containing such event
* **instance** - mandatory property that supplements *input* property (exception is in case of *noglobal* value)
  Possible *instance* values, listed by respective *input* are:
  * *encoder*:
    * *"left"*: on encoder left action
    * *"right"*: on encoder right action
    * *"push"*: on encoder push action
  * *touch*:
    * *"$n$"*; $n \in \Bbb{N}_0$: on touch button $n$
      $n$ is limited by physical UI buttons
  * *selector*:
    * *"$n$"*; $n \in \Bbb{N}_0$: on selector change to position $n$
      $n$ is limited by physical UI selector positions
  * *screen*:
    * *"$x\ y\ w\ h$"*; $x, y \in \Bbb{N}_0$ and $w, h \in \Bbb{N}$: on screen touch in region, defined by $x,$ $y,$ $w$ and $h$.
      Above, $x$ and $y$ represents horizontal and vertical screen coordinate respectively, measured from the upper-left corner, starting with 0.
      $w$ and $h$ represents width and height of a region respectively, including the pixel $x$ and $y$.
  * *time*:
    * *"$n$"*; $n \in \Bbb{R}^+$: on $n$ seconds lapsed
* **action** - mandatory property that defines an action that follows the event (exception is in case of *noglobal* value)
  Possible *action* values are:
  * *"parent"* - move to parent node
  * *"child"* - move to the first child
  * *"next"* - move to next sibling
  * *"previous"* - move to previous sibling
  * *"jump"* - jumps to location, defined by *target* property
* **target** - mandatory property in case *jump* is the selected event action.
  optional property in case *child* is the selected event action.
  Value of *target* property must be an absolute or relative UNIX-style path in case *jump* is the active *action* value.
  > Some example paths:
  > `/Standby`
  > `/Standby/MenuAuto/G003`
  > `G003` equals to `./G003` and `/Standby/MenuAuto/G003`
  > `../MenuAuto` equals to `/Standby/MenuAuto`
* **key** - mandatory property for *encoder*, *touch*, *selector*, *screen* and *time* types of *input* property.
  It defines the name(key) to which the event will be assigned and may be accessed by.

##### Global events
Events of the root node are considered global and apply to all nodes, except the ones that the event jump action points to and those that are marked with *noglobal* input.
In case of global actions, the only allowed *action* value is *jump* and the value of a *location* property must me an absolute path.


## 3. Formatting

The following snippet represents a XML for a device of given type. It consists of a few different models (M01, M02) and brands (B01, B02).

```XML
<root version="1.0">
  <tree model="M01" brand="B02">
    <node name="root">
       <event key="standby" group="button" instance="0" method="push" args="" action="jump" target="/Standby" />
      <node name="Standby" view="standby">
        <event key="wakeup" input="encoder" instance="push" action="child" />
        <node name="MenuAuto" view="auto_menu" />
      </node>
    </node>
  </tree>
  <tree model="M02" brand="B01">
    <node name="root">
       <event key="standby" group="button" instance="0" method="push" args="" action="jump" target="/Standby" />
      <node name="Standby" view="standby">
        <event key="wakeup" input="encoder" instance="push" action="child" />
        <node name="MenuAuto" view="auto_menu">
          <event key="enter"  input="encoder" instance="'push'" action="child" />
          <subtree content="">
        </node>
      </node>
    </node>
  </tree>
</root>
```

## 4. Objects

```mermaid
graph TB
MW[MenuWalker]-->Dev["device<br/>(Device)"]
MW-->Node["current<br/>(Node)"]
Node-->name("name<br/>(str)")
Node-->parent("parent<br/>(Node)")
Node-->child1
subgraph children
  child1("child1<br/>(Node)")-->child2("child2<br/>(Node)")
end
Node-->NodeData["data<br/>(NodeData)"]
subgraph events
  event1("key(str)")-.->Event["event<br/>(Event)"]
  Event-->event_group("group<br/>(str)")
  Event-->event_instance("instance<br/>(str)")
  Event-->Action["action<br/>(Action)"]
  Action-->action_type("type<br/>(str)")
  Action-->action_target("target<br/>(str)")
end
Node-->event1
subgraph images
  data_image1("key(str)")-.->data_image_file1("file<br/>name<br/>(str)")
end
NodeData-->data_image1
subgraph strings
  data_string1("key(str)")-.->data_string_tt1("translation<br>table(dict)")
end
NodeData-->data_string1
subgraph view regions
  data_roi1("key(str)")-.->data_roi_roi1("roi(ROI)")
end
NodeData-->data_roi1

linkStyle 5 stroke-width:0;
classDef Class fill:#9fdf9f,stroke:#267326,stroke-width::2px;
class MW,Dev,Node,NodeData,Event,Action,Layout Class
```